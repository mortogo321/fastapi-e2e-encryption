import base64

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.asymmetric.types import PrivateKeyTypes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def decrypt_hybrid_payload(
    encrypted_data: str,
    encrypted_key: str,
    iv: str,
    private_key: PrivateKeyTypes,
) -> str:
    """
    Decrypt hybrid-encrypted payload.

    1. Decrypt the AES key using RSA-OAEP
    2. Decrypt the data using AES-GCM
    """
    # Decode base64 inputs
    encrypted_data_bytes = base64.b64decode(encrypted_data)
    encrypted_key_bytes = base64.b64decode(encrypted_key)
    iv_bytes = base64.b64decode(iv)

    # Decrypt the AES key with RSA-OAEP
    aes_key = private_key.decrypt(  # type: ignore
        encrypted_key_bytes,
        padding.OAEP(
            mgf=padding.MGF1(algorithm=hashes.SHA256()),
            algorithm=hashes.SHA256(),
            label=None,
        ),
    )

    # Decrypt the data with AES-GCM
    aesgcm = AESGCM(aes_key)
    decrypted_data = aesgcm.decrypt(iv_bytes, encrypted_data_bytes, None)

    return decrypted_data.decode("utf-8")
