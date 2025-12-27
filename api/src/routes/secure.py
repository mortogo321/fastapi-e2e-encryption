import base64
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import get_settings
from src.crypto import (
    KeyManager,
    compute_blind_index,
    decrypt_hybrid_payload,
    encrypt_for_storage,
)
from src.database import NationalIdRecord, get_db
from src.middleware import verify_api_key
from src.schemas import (
    EncryptedPayload,
    PublicKeyResponse,
    SearchRequest,
    SearchResponse,
    SubmitResponse,
    validate_thai_national_id,
)

# Dependency injection types
DbSession = Annotated[AsyncSession, Depends(get_db)]
ApiKey = Annotated[str, Depends(verify_api_key)]

router = APIRouter(prefix="/secure", tags=["Secure"])

# Initialize key manager
key_manager = KeyManager()


def init_keys() -> None:
    """Initialize keys from settings."""
    settings = get_settings()
    if settings.rsa_private_key and settings.rsa_public_key:
        key_manager.add_key(
            version=settings.current_key_version,
            private_key_pem=settings.rsa_private_key,
            public_key_pem=settings.rsa_public_key,
        )
        key_manager.set_current_version(settings.current_key_version)
    else:
        # Generate keys for development
        private_pem, public_pem = KeyManager.generate_key_pair()
        key_manager.add_key(
            version="v1", private_key_pem=private_pem, public_key_pem=public_pem
        )


@router.get("/public-key", response_model=PublicKeyResponse)
async def get_public_key(
    _: ApiKey,
) -> PublicKeyResponse:
    """Get the server's public key for client-side encryption."""
    if not key_manager._keys:
        init_keys()

    return PublicKeyResponse(
        public_key=key_manager.get_public_key_pem(),
        key_version=key_manager.current_version,
    )


@router.post("/submit", response_model=SubmitResponse)
async def submit_encrypted_data(
    payload: EncryptedPayload,
    db: DbSession,
    _: ApiKey,
) -> SubmitResponse:
    """
    Receive encrypted National ID, decrypt, and store securely.

    Process:
    1. Decrypt the hybrid-encrypted payload using RSA + AES
    2. Re-encrypt for storage using randomized encryption
    3. Create blind index for searching
    4. Store both in database
    """
    if not key_manager._keys:
        init_keys()

    settings = get_settings()

    try:
        # Get the appropriate key version
        key_version = payload.key_version or key_manager.current_version
        private_key = key_manager.get_private_key(key_version)

        # Decrypt the hybrid-encrypted payload
        national_id = decrypt_hybrid_payload(
            encrypted_data=payload.encrypted_data,
            encrypted_key=payload.encrypted_key,
            iv=payload.iv,
            private_key=private_key,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Decryption failed: {e!s}",
        ) from e

    # Validate decrypted National ID (never trust frontend)
    try:
        national_id = validate_thai_national_id(national_id)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid National ID: {e!s}",
        ) from e

    # Encrypt for storage (randomized - different ciphertext each time)
    encrypted_data, encryption_iv, encryption_key = encrypt_for_storage(national_id)

    # Create blind index for searching (deterministic)
    if settings.hmac_secret_key:
        hmac_key = base64.b64decode(settings.hmac_secret_key)
    else:
        hmac_key = b"dev-hmac-key-change-in-prod"
    blind_index = compute_blind_index(national_id, hmac_key)

    # Upsert: update if exists, insert if not
    existing = await db.execute(
        select(NationalIdRecord).where(NationalIdRecord.blind_index == blind_index)
    )
    record = existing.scalars().first()

    if record:
        # Update existing record with new encryption
        record.encrypted_data = encrypted_data
        record.encryption_iv = encryption_iv
        record.encryption_key = encryption_key
        record.key_version = key_manager.current_version
        message = "National ID updated securely"
    else:
        # Insert new record
        record = NationalIdRecord(
            encrypted_data=encrypted_data,
            encryption_iv=encryption_iv,
            encryption_key=encryption_key,
            blind_index=blind_index,
            key_version=key_manager.current_version,
        )
        db.add(record)
        message = "National ID stored securely"

    await db.flush()

    return SubmitResponse(id=record.id, message=message)


@router.post("/search", response_model=SearchResponse)
async def search_national_id(
    request: SearchRequest,
    db: DbSession,
    _: ApiKey,
) -> SearchResponse:
    """
    Search for a National ID using blind index (exact match).

    The search is performed on the HMAC hash, not the plaintext,
    ensuring the search query is never exposed.
    """
    settings = get_settings()

    # Compute blind index for the search query
    if settings.hmac_secret_key:
        hmac_key = base64.b64decode(settings.hmac_secret_key)
    else:
        hmac_key = b"dev-hmac-key-change-in-prod"
    search_index = compute_blind_index(request.national_id, hmac_key)

    # Search by blind index (use first() to handle duplicates)
    result = await db.execute(
        select(NationalIdRecord).where(NationalIdRecord.blind_index == search_index)
    )
    record = result.scalars().first()

    if record:
        return SearchResponse(
            found=True,
            record_id=record.id,
            message="National ID found",
        )

    return SearchResponse(
        found=False,
        record_id=None,
        message="National ID not found",
    )
