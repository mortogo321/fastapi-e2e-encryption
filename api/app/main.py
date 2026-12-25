import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Security, status
from fastapi.responses import JSONResponse
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import keys
from app.database import Record, engine, get_session, prepare_database
from app.logs import set_up_logs
from app.messages import EncryptedText
from app.national_id import parse_national_id
from app.settings import settings

set_up_logs(settings.LOG_LEVEL)


class PublicKey(BaseModel):
    """The browser encrypts with this key. Only the API can decrypt the result."""

    key_id: str
    public_key: str


class RecordInfo(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    created_at: datetime


class SaveResult(BaseModel):
    record: RecordInfo
    # False if this ID was already there
    created: bool


class SearchResult(BaseModel):
    record: RecordInfo | None


def check_api_key(api_key: Annotated[str, Security(APIKeyHeader(name="X-API-Key"))]) -> None:
    # Takes the same time for every wrong key, so that nobody can guess it digit by digit
    if not secrets.compare_digest(api_key.encode(), settings.API_KEY.get_secret_value().encode()):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "The API key is wrong")


def read_national_id(message: EncryptedText, purpose: str) -> str:
    text = message.decrypt(purpose)
    try:
        return parse_national_id(text)
    except ValueError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from None


async def find_record(session: AsyncSession, indexes: list[bytes]) -> Record | None:
    return await session.scalar(select(Record).where(Record.search_index.in_(indexes)))


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    try:
        await prepare_database()
        yield
    finally:
        await engine.dispose()


SessionDep = Annotated[AsyncSession, Depends(get_session)]

app = FastAPI(title="FastAPI E2E Encryption", version="2.0.0", lifespan=lifespan)
# Everything in here needs the API key
router = APIRouter(prefix="/api", dependencies=[Depends(check_api_key)])


@app.exception_handler(Exception)
async def handle_error(_request: Request, _error: Exception) -> JSONResponse:
    """Return a `detail` that the page can show. The log has the real reason."""
    detail = "Something went wrong. Please try again later."
    return JSONResponse({"detail": detail}, status.HTTP_500_INTERNAL_SERVER_ERROR)


@app.get("/health")
async def health() -> dict[str, str]:
    """Show that the API is running."""
    return {"status": "ok"}


@router.get("/public-key")
async def get_public_key() -> PublicKey:
    """Return the key for the next message. It can change, so do not keep it."""
    newest_key = keys.private_keys[0]
    return PublicKey(key_id=newest_key.id, public_key=newest_key.public_key)


@router.post("/records")
async def save(message: EncryptedText, session: SessionDep) -> SaveResult:
    """Save a national ID, encrypted for the purpose `save`. Each ID is saved only once."""
    national_id = read_national_id(message, "save")
    # With every key, because an old record has the index of an old key
    indexes = [key.index(national_id) for key in keys.data_keys]
    async with session.begin():
        # Requests with the same ID wait for each other here, so that only one of them adds it
        for index in sorted(indexes):
            lock = int.from_bytes(index[:8], signed=True)
            await session.execute(select(func.pg_advisory_xact_lock(lock)))
        record = await find_record(session, indexes)
        created = record is None
        if record is None:
            newest_key = keys.data_keys[0]
            record = Record(
                key_id=newest_key.id,
                encrypted_id=newest_key.encrypt(national_id),
                search_index=newest_key.index(national_id),
            )
            session.add(record)
    return SaveResult(record=RecordInfo.model_validate(record), created=created)


@router.post("/records/search")
async def search(message: EncryptedText, session: SessionDep) -> SearchResult:
    """Find the record of a national ID, encrypted for the purpose `search`."""
    national_id = read_national_id(message, "search")
    record = await find_record(session, [key.index(national_id) for key in keys.data_keys])
    return SearchResult(record=RecordInfo.model_validate(record) if record else None)


app.include_router(router)
