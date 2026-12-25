#!/usr/bin/env bash
# Writes .env with new random keys. The Makefile runs this only if there is no .env yet.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -e .env ]; then
  echo "There already is a .env. Without its keys, nobody can read the saved records." >&2
  exit 1
fi

api_key=$(openssl rand -hex 32)
private_key=$(openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -outform DER | openssl base64 -A)
data_key=$(openssl rand -hex 32)
postgres_password=$(openssl rand -hex 32)

# Only you can read the file
umask 077
cat > .env <<END
# Keep a copy of this file in a safe place. Without DATA_KEYS, nobody can read the saved records.
# The README lists all settings, and explains how to change a key.

# The server of the page shows this to the API
API_KEY=$api_key

# Decrypts what the browser sends. A new key goes in front of the old one, with a comma between them.
PRIVATE_KEYS=$private_key

# Encrypts the records in the database. A new key goes in front of the old one, like above.
DATA_KEYS=$data_key

# Docker Compose creates the database with this password
POSTGRES_PASSWORD=$postgres_password
END
echo "Created .env with new keys"
