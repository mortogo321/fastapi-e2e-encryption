from dataclasses import dataclass

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric.types import (
    PrivateKeyTypes,
    PublicKeyTypes,
)


@dataclass
class KeyPair:
    private_key: PrivateKeyTypes
    public_key: PublicKeyTypes
    version: str


class KeyManager:
    """Manages encryption keys with versioning for key rotation."""

    def __init__(self) -> None:
        self._keys: dict[str, KeyPair] = {}
        self._current_version: str = "v1"

    def add_key(
        self,
        version: str,
        private_key_pem: str,
        public_key_pem: str,
    ) -> None:
        """Add a key pair with a specific version."""
        private_key = serialization.load_pem_private_key(
            private_key_pem.encode(),
            password=None,
        )
        public_key = serialization.load_pem_public_key(public_key_pem.encode())

        self._keys[version] = KeyPair(
            private_key=private_key,
            public_key=public_key,
            version=version,
        )

    def set_current_version(self, version: str) -> None:
        """Set the current key version for new encryptions."""
        if version not in self._keys:
            raise ValueError(f"Key version {version} not found")
        self._current_version = version

    def get_private_key(self, version: str | None = None) -> PrivateKeyTypes:
        """Get private key by version, defaults to current."""
        v = version or self._current_version
        if v not in self._keys:
            raise ValueError(f"Key version {v} not found")
        return self._keys[v].private_key

    def get_public_key(self, version: str | None = None) -> PublicKeyTypes:
        """Get public key by version, defaults to current."""
        v = version or self._current_version
        if v not in self._keys:
            raise ValueError(f"Key version {v} not found")
        return self._keys[v].public_key

    def get_public_key_pem(self, version: str | None = None) -> str:
        """Get public key as PEM string."""
        public_key = self.get_public_key(version)
        pem_bytes = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        return pem_bytes.decode()

    @property
    def current_version(self) -> str:
        return self._current_version

    @staticmethod
    def generate_key_pair() -> tuple[str, str]:
        """Generate a new RSA key pair (for development/testing)."""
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
