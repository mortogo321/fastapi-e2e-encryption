import json
from pathlib import Path

from fastapi import HTTPException, Security, status
from fastapi.security import APIKeyHeader

from src.config import get_settings

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

# Cache for API keys
_api_keys: set[str] | None = None


def load_api_keys() -> set[str]:
    """Load API keys from JSON file or environment."""
    global _api_keys

    if _api_keys is not None:
        return _api_keys

    settings = get_settings()
    keys: set[str] = set()

    # Load from JSON file if exists
    api_keys_file = Path("/app/api_keys.json")
    if not api_keys_file.exists():
        api_keys_file = Path("api_keys.json")

    if api_keys_file.exists():
        try:
            with open(api_keys_file) as f:
                data = json.load(f)
                if isinstance(data, dict) and "keys" in data:
                    keys.update(data["keys"])
                elif isinstance(data, list):
                    keys.update(data)
        except (OSError, json.JSONDecodeError):
            pass

    # Also add key from environment if set
    if settings.api_key:
        keys.add(settings.api_key)

    _api_keys = keys
    return _api_keys


def reload_api_keys() -> None:
    """Force reload of API keys."""
    global _api_keys
    _api_keys = None
    load_api_keys()


async def verify_api_key(api_key: str | None = Security(api_key_header)) -> str:
    """Verify API key from header."""
    keys = load_api_keys()

    # Skip validation if no API keys configured (development mode)
    if not keys:
        return "dev-mode"

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing API key. Provide X-API-Key header.",
        )

    if api_key not in keys:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid API key",
        )

    return api_key
