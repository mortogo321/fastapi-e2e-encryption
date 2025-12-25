#!/bin/sh
set -e

# Install deps if node_modules missing (first run)
if [ ! -d "/app/.venv" ] || [ -z "$(ls -A /app/.venv 2>/dev/null)" ]; then
    echo "Installing Python dependencies..."
    pip install --no-cache-dir -r requirements.txt
fi

# Generate keys if not provided (development only)
if [ -z "$RSA_PRIVATE_KEY" ] || [ -z "$RSA_PUBLIC_KEY" ]; then
    echo "No encryption keys found, generating for development..."
    python /app/scripts/generate_keys.py > /tmp/keys.txt
    echo "Keys generated (check logs for values)"
fi

# Start with hot reload
exec uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
