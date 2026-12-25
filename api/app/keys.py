import hmac
import os
import re
from base64 import b64decode, b64encode
from hashlib import sha256

from cryptography.hazmat.primitives.asymmetric.padding import MGF1, OAEP
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
    load_der_private_key,
)

from app.settings import settings


class PrivateKey:
    """Decrypts what the browser encrypts with the public key."""

    def __init__(self, secret: str) -> None:
        try:
            key = load_der_private_key(b64decode(secret, validate=True), password=None)
        except ValueError:
            key = None
        if not isinstance(key, RSAPrivateKey):
            raise ValueError("Each of the PRIVATE_KEYS has to be an RSA key (DER, in base64)")
        public_key = key.public_key().public_bytes(Encoding.DER, PublicFormat.SubjectPublicKeyInfo)
        self.id = sha256(public_key).hexdigest()[:16]
        self.public_key = b64encode(public_key).decode()
        self._key = key

    def decrypt(self, data: bytes) -> bytes:
        return self._key.decrypt(data, OAEP(MGF1(SHA256()), SHA256(), label=None))


class DataKey:
    """Encrypts national IDs for the database, and makes it possible to search for them."""

    def __init__(self, secret: str) -> None:
        if not re.fullmatch(r"[0-9a-fA-F]{64}", secret):
            raise ValueError("Each of the DATA_KEYS has to be 64 hexadecimal digits")
        master_key = bytes.fromhex(secret)

        def derive(purpose: bytes) -> bytes:
            return HKDF(SHA256(), length=32, salt=None, info=purpose).derive(master_key)

        # 12 characters, so that the logs never take it for a national ID
        self.id = derive(b"key id")[:6].hex()
        self._cipher = AESGCM(derive(b"encryption"))
        self._index_key = derive(b"search index")

    def index(self, national_id: str) -> bytes:
        """Return a code that is always the same for this ID. Without the key, it says nothing."""
        return hmac.digest(self._index_key, national_id.encode(), "sha256")

    def encrypt(self, national_id: str) -> bytes:
        """Encrypt an ID. The result is different every time."""
        iv = os.urandom(12)
        # With the index, so that nobody can swap the encrypted IDs of two records
        return iv + self._cipher.encrypt(iv, national_id.encode(), self.index(national_id))

    def decrypt(self, encrypted_id: bytes, index: bytes) -> str:
        return self._cipher.decrypt(encrypted_id[:12], encrypted_id[12:], index).decode()


# In both, the first key is the newest one, which encrypts. The others can still decrypt.
private_keys = [PrivateKey(key.get_secret_value()) for key in settings.PRIVATE_KEYS]
data_keys = [DataKey(key.get_secret_value()) for key in settings.DATA_KEYS]
