# FastAPI E2E Encryption Bridge

![CI](https://github.com/mortogo321/fastapi-e2e-encryption/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.13-blue)
![Bun](https://img.shields.io/badge/bun-1.4.2-black)
![License](https://img.shields.io/badge/license-MIT-green)

End-to-end encrypted PII transmission system with hybrid encryption (RSA + AES-256-GCM).

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Web Client    │────▶│   Python API    │────▶│   PostgreSQL    │
│   (Bun/Hono)    │     │   (FastAPI)     │     │                 │
│   Port: 3000    │     │   Port: 8000    │     │   Port: 5432    │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

## Quick Start

```bash
# Development (with hot reload)
cd docker && docker compose -f compose.development.yml up --build

# Access
# Web UI:   http://localhost:3000
# API:      http://localhost:8000
# Swagger:  http://localhost:8000/docs
```

## Project Structure

```
├── api/                        # Python FastAPI backend
│   ├── src/
│   │   ├── crypto/             # Encryption/decryption
│   │   ├── database/           # SQLAlchemy models
│   │   ├── middleware/         # API key auth
│   │   └── routes/             # Endpoints
│   ├── api_keys.json           # API keys
│   └── pyproject.toml          # Ruff, MyPy config
├── web/                        # Bun/Hono frontend
│   ├── src/
│   │   └── lib/secure-bridge.ts
│   └── biome.json              # Biome config
├── docker/
│   ├── compose.development.yml
│   └── compose.production.yml
└── docs/
    ├── key-rotation-strategy.md
    └── incident-response.md
```

## API Endpoints

All `/secure/*` endpoints require `X-API-Key` header.

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/secure/public-key` | Get RSA public key |
| POST | `/secure/submit` | Submit encrypted data |
| POST | `/secure/search` | Search by blind index |

## Code Quality

```bash
# API
cd api
ruff check src/                 # Lint
ruff format src/                # Format
mypy src/                       # Type check

# Web
cd web
bun run check                   # Lint + format (Biome)
bun run typecheck               # TypeScript
bun run quality                 # All checks
```

## Testing

```bash
# API
cd api && pytest tests/ -v

# Web
cd web && bun test
```

## CI/CD Pipeline

```
lint  →  test  →  build  →  deploy
```

| Stage | Jobs | Trigger |
|-------|------|---------|
| **lint** | `lint:api`, `lint:web` | On file changes (`api/**/*`, `web/**/*`) |
| **test** | `test:api`, `test:web` | On file changes (`api/**/*`, `web/**/*`) |
| **build** | `build:api`, `build:web` | `main` branch only |
| **deploy** | `deploy:staging` | `dev` branch (manual) |
| | `deploy:production` | `main` branch (manual) |

### Tools

- **API**: Ruff (lint/format), MyPy (types), Pytest (tests)
- **Web**: Biome (lint/format), TypeScript, Bun test

## Environment Variables

### API (`api/.env.*`)

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL connection |
| `CORS_ORIGINS` | Allowed origins |
| `RSA_PRIVATE_KEY` | Private key (base64) |
| `RSA_PUBLIC_KEY` | Public key (base64) |
| `HMAC_SECRET_KEY` | HMAC key (base64) |

### Web (`web/.env.*`)

| Variable | Description |
|----------|-------------|
| `API_URL` | Backend API URL |
| `API_KEY` | API key for auth |

## Security Features

- **Hybrid Encryption**: RSA-OAEP + AES-256-GCM
- **Blind Indexing**: HMAC-SHA256 for searchable encryption
- **Key Versioning**: Zero-downtime rotation
- **API Key Auth**: X-API-Key header required
- **Non-root containers**: Hardened Docker images

## License

MIT — see [LICENSE](LICENSE).
