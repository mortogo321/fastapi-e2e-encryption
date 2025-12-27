#!/bin/sh
set -e

# Install deps if node_modules missing (first run)
if [ ! -d "/app/node_modules" ] || [ -z "$(ls -A /app/node_modules 2>/dev/null)" ]; then
    echo "Installing Node dependencies..."
    bun install
fi

# Load env from mounted .env file (allows hot reload of env)
if [ -f "/app/.env" ]; then
    export $(grep -v '^#' /app/.env | xargs)
fi

# Start with hot reload
exec bun run --hot src/server.ts
