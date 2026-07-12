#!/usr/bin/env python3
"""Generate RSA key pair and HMAC secret for secure encryption."""

import base64
import secrets
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def generate_rsa_keypair() -> tuple[str, str]:
    """Generate RSA-2048 key pair."""
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    public_key = private_key.public_key()

    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode()

    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()

    return private_pem, public_pem


def generate_hmac_key() -> str:
    """Generate 256-bit HMAC key."""
    return base64.b64encode(secrets.token_bytes(32)).decode()


def main():
    print("Generating encryption keys...\n")

    private_pem, public_pem = generate_rsa_keypair()
    hmac_key = generate_hmac_key()

    # Base64 encode for env var storage
    private_b64 = base64.b64encode(private_pem.encode()).decode()
    public_b64 = base64.b64encode(public_pem.encode()).decode()

    print("=" * 60)
    print("RSA PRIVATE KEY (base64 for env var):")
    print("=" * 60)
    print(private_b64)
    print()

    print("=" * 60)
    print("RSA PUBLIC KEY (base64 for env var):")
    print("=" * 60)
    print(public_b64)
    print()

    print("=" * 60)
    print("HMAC SECRET KEY (base64):")
    print("=" * 60)
    print(hmac_key)
    print()

    print("=" * 60)
    print("Add to .env.production or GitLab CI/CD Variables:")
    print("=" * 60)
    print(f"RSA_PRIVATE_KEY={private_b64}")
    print(f"RSA_PUBLIC_KEY={public_b64}")
    print(f"HMAC_SECRET_KEY={hmac_key}")


if __name__ == "__main__":
    main()
