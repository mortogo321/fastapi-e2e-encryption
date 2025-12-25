import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def encrypt_for_storage(
    plaintext: str, key: bytes | None = None
) -> tuple[str, str, str]:
    """
    Encrypt data for storage using randomized encryption (AES-256-GCM).

    Each encryption produces different ciphertext even for the same input
    due to random IV generation.

    Returns:
        Tuple of (encrypted_data_b64, iv_b64, key_b64)
    """
    if key is None:
        key = AESGCM.generate_key(bit_length=256)

    iv = os.urandom(12)  # 96-bit IV for GCM
    aesgcm = AESGCM(key)

    ciphertext = aesgcm.encrypt(iv, plaintext.encode("utf-8"), None)

    return (
        base64.b64encode(ciphertext).decode(),
        base64.b64encode(iv).decode(),
        base64.b64encode(key).decode(),
    )


def decrypt_from_storage(encrypted_data: str, iv: str, key: str) -> str:
    """Decrypt data from storage."""
    encrypted_bytes = base64.b64decode(encrypted_data)
    iv_bytes = base64.b64decode(iv)
    key_bytes = base64.b64decode(key)

    aesgcm = AESGCM(key_bytes)
    plaintext = aesgcm.decrypt(iv_bytes, encrypted_bytes, None)

    return plaintext.decode("utf-8")
