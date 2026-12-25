from collections.abc import AsyncIterator
from datetime import datetime
from uuid import UUID, uuid7

from sqlalchemy import DateTime, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app import keys
from app.settings import settings

engine = create_async_engine(
    settings.database_url,
    pool_pre_ping=True,
    # Seconds to wait for a connection and for a statement
    connect_args={"timeout": 5, "command_timeout": 30},
)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Base class for SQLAlchemy models."""


class Record(Base):
    """A national ID, which only the API can read."""

    __tablename__ = "records"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid7)
    # Which one of the DATA_KEYS this record needs
    key_id: Mapped[str] = mapped_column(index=True)
    encrypted_id: Mapped[bytes]
    # Finds a record without decrypting the others
    search_index: Mapped[bytes] = mapped_column(unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


async def get_session() -> AsyncIterator[AsyncSession]:
    """Give each request its own database session."""
    async with SessionLocal() as session:
        yield session


async def prepare_database() -> None:
    """Create the table, and check that DATA_KEYS has the keys of all records."""
    async with engine.begin() as connection:
        # Several servers can start at once. The lock lets one after the other do this.
        await connection.execute(select(func.pg_advisory_xact_lock(1)))
        await connection.run_sync(Base.metadata.create_all)
        # Without this check, the records of a missing key would look like they do not exist
        known_ids = [key.id for key in keys.data_keys]
        missing_id = await connection.scalar(
            select(Record.key_id).where(Record.key_id.not_in(known_ids)).limit(1)
        )
    if missing_id:
        raise RuntimeError(
            f"Some records need the key {missing_id}, which is not in DATA_KEYS. "
            "Put it back, and remove it after `make rotate`."
        )
