from pydantic import BaseModel, Field, field_validator


def validate_thai_national_id(value: str) -> str:
    """Validate Thai National ID (13 digits with checksum)."""
    value = value.strip()

    if not value:
        raise ValueError("National ID is required")

    if not value.isdigit():
        raise ValueError("National ID must contain only digits")

    if len(value) != 13:
        raise ValueError("National ID must be exactly 13 digits")

    # Checksum validation
    total = sum(int(value[i]) * (13 - i) for i in range(12))
    check_digit = (11 - (total % 11)) % 10

    if int(value[12]) != check_digit:
        raise ValueError("Invalid National ID checksum")

    return value


class EncryptedPayload(BaseModel):
    """Payload from the Secure Bridge client library."""

    encrypted_data: str = Field(..., description="AES-GCM encrypted data (base64)")
    encrypted_key: str = Field(..., description="RSA-encrypted AES key (base64)")
    iv: str = Field(..., description="Initialization vector (base64)")
    key_version: str | None = Field(None, description="Key version used for encryption")


class SubmitResponse(BaseModel):
    """Response after storing encrypted data."""

    id: str = Field(..., description="Record ID")
    message: str = Field(default="Data stored securely")


class SearchRequest(BaseModel):
    """Request to search for a National ID."""

    national_id: str = Field(..., description="National ID to search for")

    @field_validator("national_id")
    @classmethod
    def validate_national_id(cls, v: str) -> str:
        return validate_thai_national_id(v)


class SearchResponse(BaseModel):
    """Response from search endpoint."""

    found: bool
    record_id: str | None = None
    message: str


class PublicKeyResponse(BaseModel):
    """Response containing the server's public key."""

    public_key: str = Field(..., description="RSA public key in PEM format")
    key_version: str = Field(..., description="Current key version")


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "healthy"
    service: str = "secure-bridge-api"
