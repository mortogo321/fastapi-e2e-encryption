import pytest

from src.crypto import (
    KeyManager,
    compute_blind_index,
    decrypt_hybrid_payload,
    encrypt_for_storage,
)
from src.crypto.encryption import decrypt_from_storage


class TestKeyManager:
    def test_generate_key_pair(self):
        private_pem, public_pem = KeyManager.generate_key_pair()
        assert "-----BEGIN PRIVATE KEY-----" in private_pem
        assert "-----BEGIN PUBLIC KEY-----" in public_pem

    def test_add_and_get_keys(self):
        km = KeyManager()
        private_pem, public_pem = KeyManager.generate_key_pair()

        km.add_key("v1", private_pem, public_pem)
        km.set_current_version("v1")

        assert km.get_private_key("v1") is not None
        assert km.get_public_key("v1") is not None
        assert km.current_version == "v1"

    def test_key_version_not_found(self):
        km = KeyManager()
        with pytest.raises(ValueError, match="Key version v99 not found"):
            km.get_private_key("v99")


class TestEncryption:
    def test_encrypt_for_storage_randomized(self):
        """Same input should produce different ciphertext."""
        plaintext = "1234567890123"

        result1 = encrypt_for_storage(plaintext)
        result2 = encrypt_for_storage(plaintext)

        # Different ciphertext
        assert result1[0] != result2[0]
        # Different IVs
        assert result1[1] != result2[1]

    def test_encrypt_decrypt_roundtrip(self):
        plaintext = "1234567890123"

        encrypted_data, iv, key = encrypt_for_storage(plaintext)
        decrypted = decrypt_from_storage(encrypted_data, iv, key)

        assert decrypted == plaintext

    def test_encrypt_unicode(self):
        plaintext = "สวัสดี-日本語-🔐"
        encrypted_data, iv, key = encrypt_for_storage(plaintext)
        decrypted = decrypt_from_storage(encrypted_data, iv, key)
        assert decrypted == plaintext


class TestBlindIndex:
    def test_blind_index_deterministic(self):
        """Same input should produce same hash."""
        data = "1234567890123"
        key = b"test-hmac-key"

        index1 = compute_blind_index(data, key)
        index2 = compute_blind_index(data, key)

        assert index1 == index2

    def test_blind_index_different_inputs(self):
        """Different inputs should produce different hashes."""
        key = b"test-hmac-key"

        index1 = compute_blind_index("1234567890123", key)
        index2 = compute_blind_index("9876543210987", key)

        assert index1 != index2

    def test_blind_index_different_keys(self):
        """Same input with different keys should produce different hashes."""
        data = "1234567890123"

        index1 = compute_blind_index(data, b"key1")
        index2 = compute_blind_index(data, b"key2")

        assert index1 != index2


class TestHybridDecryption:
    def test_hybrid_decryption(self):
        """Test the full hybrid decryption flow."""
        import base64
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.asymmetric import padding
        from cryptography.hazmat.primitives import hashes
        import os

        # Generate keys
        km = KeyManager()
        private_pem, public_pem = KeyManager.generate_key_pair()
        km.add_key("v1", private_pem, public_pem)

        plaintext = "1234567890123"

        # Simulate client-side encryption
        aes_key = AESGCM.generate_key(bit_length=256)
        iv = os.urandom(12)
        aesgcm = AESGCM(aes_key)
        encrypted_data = aesgcm.encrypt(iv, plaintext.encode(), None)

        # Encrypt AES key with RSA
        public_key = km.get_public_key("v1")
        encrypted_key = public_key.encrypt(  # type: ignore
            aes_key,
            padding.OAEP(
                mgf=padding.MGF1(algorithm=hashes.SHA256()),
                algorithm=hashes.SHA256(),
                label=None,
            ),
        )

        # Decrypt on server
        decrypted = decrypt_hybrid_payload(
            encrypted_data=base64.b64encode(encrypted_data).decode(),
            encrypted_key=base64.b64encode(encrypted_key).decode(),
            iv=base64.b64encode(iv).decode(),
            private_key=km.get_private_key("v1"),
        )

        assert decrypted == plaintext
