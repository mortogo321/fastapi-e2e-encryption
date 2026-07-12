from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # Ignore extra env vars like POSTGRES_USER
    )

    app_name: str = "Secure Verification Service"
    debug: bool = False

    # API Key authentication
    api_key: str = ""

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@db:5432/uppass"

    # Encryption keys (base64 encoded)
    rsa_private_key: str = ""
    rsa_public_key: str = ""

    # HMAC key for blind indexing
    hmac_secret_key: str = ""

    # Current key version for key rotation
    current_key_version: str = "v1"

    # CORS
    cors_origins: list[str] = ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
