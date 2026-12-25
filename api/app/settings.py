from typing import Annotated, Any, Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    """Settings from environment variables. The README describes each one."""

    # Error messages end up in the log, so they must not contain the keys
    model_config = SettingsConfigDict(env_ignore_empty=True, hide_input_in_errors=True)

    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    API_KEY: SecretStr = Field(min_length=32)
    # The newest key is the first one. NoDecode, because these are not JSON.
    PRIVATE_KEYS: Annotated[list[SecretStr], NoDecode, Field(min_length=1)]
    DATA_KEYS: Annotated[list[SecretStr], NoDecode, Field(min_length=1)]

    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "encryption"
    POSTGRES_USER: str = "encryption"
    POSTGRES_PASSWORD: SecretStr

    @field_validator("PRIVATE_KEYS", "DATA_KEYS", mode="before")
    @classmethod
    def split_keys(cls, value: Any) -> Any:
        if isinstance(value, str):
            return [key.strip() for key in value.split(",") if key.strip()]
        return value

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+asyncpg",
            username=self.POSTGRES_USER,
            password=self.POSTGRES_PASSWORD.get_secret_value(),
            host=self.POSTGRES_HOST,
            port=self.POSTGRES_PORT,
            database=self.POSTGRES_DB,
        )


settings = Settings()
