from datetime import datetime
from uuid import uuid4

from sqlalchemy import DateTime, Index, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class NationalIdRecord(Base):
    """
    Stores encrypted National ID with blind index for searching.

    - encrypted_data: Randomized AES-256-GCM encrypted National ID
    - encryption_iv: IV used for the encryption
    - encryption_key: Encrypted DEK (Data Encryption Key)
    - blind_index: HMAC-SHA256 hash for exact-match searching
    - key_version: Version of the key used (for key rotation)
    """

    __tablename__ = "national_id_records"

    id: Mapped[str] = mapped_column(
        UUID(as_uuid=False),
        primary_key=True,
        default=lambda: str(uuid4()),
    )

    # Column A: Randomized encryption for storage
    encrypted_data: Mapped[str] = mapped_column(Text, nullable=False)
    encryption_iv: Mapped[str] = mapped_column(String(32), nullable=False)
    encryption_key: Mapped[str] = mapped_column(Text, nullable=False)

    # Column B: Deterministic blind index for searching
    blind_index: Mapped[str] = mapped_column(String(64), nullable=False, index=True)

    # Key versioning for rotation
    key_version: Mapped[str] = mapped_column(String(16), nullable=False, default="v1")

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    __table_args__ = (Index("ix_blind_index_version", "blind_index", "key_version"),)
