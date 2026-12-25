"""Does the same as the page in the browser."""

import os
from base64 import b64decode, b64encode
from typing import Any

from cryptography.hazmat.primitives.asymmetric.padding import MGF1, OAEP
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.hashes import SHA256
from cryptography.hazmat.primitives.serialization import load_der_public_key
from fastapi.testclient import TestClient


def encrypt(text: str, purpose: str, public_key: dict[str, str]) -> dict[str, str]:
    """The original is encrypt() in web/src/encrypt.ts"""
    rsa_key = load_der_public_key(b64decode(public_key["public_key"]))
    assert isinstance(rsa_key, RSAPublicKey)
    aes_key, iv = AESGCM.generate_key(256), os.urandom(12)
    encrypted_key = rsa_key.encrypt(aes_key, OAEP(MGF1(SHA256()), SHA256(), label=None))
    encrypted_data = AESGCM(aes_key).encrypt(iv, text.encode(), purpose.encode())
    return {
        "key_id": public_key["key_id"],
        "encrypted_key": b64encode(encrypted_key).decode(),
        "iv": b64encode(iv).decode(),
        "encrypted_data": b64encode(encrypted_data).decode(),
    }


def send(client: TestClient, path: str, national_id: str, purpose: str) -> Any:
    message = encrypt(national_id, purpose, client.get("/api/public-key").json())
    return client.post(path, json=message)


def save(client: TestClient, national_id: str) -> Any:
    response = send(client, "/api/records", national_id, "save")
    assert response.status_code == 200, response.text
    return response.json()


def search(client: TestClient, national_id: str) -> Any:
    response = send(client, "/api/records/search", national_id, "search")
    assert response.status_code == 200, response.text
    return response.json()["record"]
