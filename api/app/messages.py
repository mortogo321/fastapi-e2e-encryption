from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi import HTTPException, status
from pydantic import Base64Bytes, BaseModel

from app import keys


class EncryptedText(BaseModel):
    """A text from encrypt() in web/src/encrypt.ts"""

    key_id: str
    encrypted_key: Base64Bytes
    iv: Base64Bytes
    encrypted_data: Base64Bytes

    def decrypt(self, purpose: str) -> str:
        """Return the text if the browser encrypted it for this purpose."""
        try:
            private_key = {key.id: key for key in keys.private_keys}[self.key_id]
            aes_key = private_key.decrypt(self.encrypted_key)
            return AESGCM(aes_key).decrypt(self.iv, self.encrypted_data, purpose.encode()).decode()
        except KeyError, ValueError, InvalidTag:
            # Does not say what went wrong, because that can help an attacker to decrypt messages
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST, "The message cannot be decrypted"
            ) from None
