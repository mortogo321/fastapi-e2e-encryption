from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi

from src.config import get_settings
from src.database import init_db
from src.routes import health_router, secure_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan handler."""
    # Startup
    await init_db()
    yield
    # Shutdown


def custom_openapi(app: FastAPI) -> Callable[[], dict[str, Any]]:
    """Custom OpenAPI schema with additional info."""

    def openapi() -> dict[str, Any]:
        if app.openapi_schema:
            return app.openapi_schema

        openapi_schema = get_openapi(
            title="Secure Verification Service",
            version="1.0.0",
            description="""
## Secure Bridge API

End-to-End encrypted PII verification service with hybrid encryption.

### Features
- **Hybrid Encryption**: RSA-OAEP + AES-256-GCM
- **Blind Indexing**: HMAC-SHA256 for searchable encryption
- **Key Versioning**: Zero-downtime key rotation support

### Encryption Flow
1. Client fetches server's RSA public key
2. Client encrypts payload with transient AES-256 key
3. Client encrypts AES key with RSA public key
4. Server decrypts and re-encrypts for storage
            """,
            routes=app.routes,
        )

        openapi_schema["info"]["contact"] = {
            "name": "Secure Bridge Team",
            "email": "security@securebridge.example.com",
        }

        openapi_schema["info"]["license"] = {
            "name": "MIT",
        }

        app.openapi_schema = openapi_schema
        return app.openapi_schema

    return openapi


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="Secure Verification Service",
        description="Secure E2E encrypted PII verification service",
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        openapi_tags=[
            {
                "name": "Health",
                "description": "Health check endpoints",
            },
            {
                "name": "Secure",
                "description": "Secure ingress and search endpoints for encrypted PII",
            },
        ],
    )

    # Custom OpenAPI
    app.openapi = custom_openapi(app)  # type: ignore[method-assign]

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Routes
    app.include_router(health_router)
    app.include_router(secure_router)

    return app


app = create_app()
