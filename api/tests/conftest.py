import asyncio
import os
import secrets
from base64 import b64encode
from collections.abc import Iterator

import pytest
from cryptography.hazmat.primitives.asymmetric.rsa import generate_private_key
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat
from fastapi.testclient import TestClient
from sqlalchemy import delete, text
from sqlalchemy.ext.asyncio import create_async_engine


def new_private_key() -> str:
    key = generate_private_key(65537, 3072)
    der = key.private_bytes(Encoding.DER, PrivateFormat.PKCS8, NoEncryption())
    return b64encode(der).decode()


# The app reads its settings when it is imported. Only the password of PostgreSQL is from .env.
os.environ |= {
    "LOG_LEVEL": "INFO",
    "API_KEY": secrets.token_hex(32),
    "PRIVATE_KEYS": new_private_key(),
    "DATA_KEYS": secrets.token_hex(32),
    "POSTGRES_DB": "encryption_test",
}

from app.database import Base, Record, engine
from app.main import app
from app.settings import settings


async def create_database() -> None:
    """Create a database for the tests only, so that they never touch your records."""
    server = create_async_engine(
        settings.database_url.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    async with server.connect() as connection:
        query = text("SELECT 1 FROM pg_database WHERE datname = :name")
        if not await connection.scalar(query, {"name": settings.POSTGRES_DB}):
            await connection.execute(text(f"CREATE DATABASE {settings.POSTGRES_DB}"))
    await server.dispose()


async def delete_records() -> None:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
        await connection.execute(delete(Record))
    await engine.dispose()


@pytest.fixture(scope="session")
def database() -> None:
    asyncio.run(create_database())


@pytest.fixture
def client(database: None) -> Iterator[TestClient]:
    """Start the API without records."""
    asyncio.run(delete_records())
    api_key = settings.API_KEY.get_secret_value()
    with TestClient(app, headers={"X-API-Key": api_key}) as client:
        yield client
