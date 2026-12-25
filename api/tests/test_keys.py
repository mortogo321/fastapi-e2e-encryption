import secrets
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import text

from app import keys
from app.database import engine, prepare_database
from app.rotate import rotate
from app.settings import Settings
from tests.browser import encrypt, save, search
from tests.conftest import new_private_key

NATIONAL_IDS = ["1234567890121", "3100600445635", "1101700230708"]


def new_data_key() -> keys.DataKey:
    return keys.DataKey(secrets.token_hex(32))


def test_a_copy_of_the_database_says_nothing() -> None:
    key = new_data_key()
    # Without a key in it, everyone could calculate the index of all IDs, and compare
    assert key.index(NATIONAL_IDS[0]) != new_data_key().index(NATIONAL_IDS[0])
    assert key.encrypt(NATIONAL_IDS[0]) != key.encrypt(NATIONAL_IDS[0])


def test_changes_the_data_key(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    assert client.portal
    records = {national_id: save(client, national_id)["record"] for national_id in NATIONAL_IDS}

    # The new key is in front of the old one, and the records still have the old one
    new_key = new_data_key()
    monkeypatch.setattr(keys, "data_keys", [new_key, *keys.data_keys])
    for national_id, record in records.items():
        assert search(client, national_id) == record
        assert save(client, national_id) == {"record": record, "created": False}

    monkeypatch.setattr("app.rotate.BATCH_SIZE", 2)
    assert client.portal.call(rotate) == len(records)
    assert client.portal.call(rotate) == 0

    # The old key is gone
    monkeypatch.setattr(keys, "data_keys", [new_key])
    client.portal.call(prepare_database)
    for national_id, record in records.items():
        assert search(client, national_id) == record


def test_needs_the_data_key_of_every_record(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert client.portal
    save(client, NATIONAL_IDS[0])
    missing_id = keys.data_keys[0].id
    monkeypatch.setattr(keys, "data_keys", [new_data_key()])
    for start in prepare_database, rotate:
        with pytest.raises(RuntimeError, match=missing_id):
            client.portal.call(start)


def test_notices_changed_records(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def swap_encrypted_ids() -> None:
        async with engine.begin() as connection:
            await connection.execute(
                text(
                    "UPDATE records SET encrypted_id = other.encrypted_id "
                    "FROM records other WHERE other.id != records.id"
                )
            )

    assert client.portal
    for national_id in NATIONAL_IDS[:2]:
        save(client, national_id)
    client.portal.call(swap_encrypted_ids)
    monkeypatch.setattr(keys, "data_keys", [new_data_key(), *keys.data_keys])
    with pytest.raises(RuntimeError, match="Somebody changed record"):
        client.portal.call(rotate)


def test_changes_the_private_key(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    old_key = client.get("/api/public-key").json()
    new_key = keys.PrivateKey(new_private_key())
    monkeypatch.setattr(keys, "private_keys", [new_key, *keys.private_keys])

    assert client.get("/api/public-key").json()["key_id"] == new_key.id != old_key["key_id"]
    # A page that got the old key just before the change
    message = encrypt(NATIONAL_IDS[0], "search", old_key)
    assert client.post("/api/records/search", json=message).status_code == 200


@pytest.mark.parametrize("name", ["API_KEY", "PRIVATE_KEYS", "DATA_KEYS", "POSTGRES_PASSWORD"])
def test_does_not_start_without_a_key(monkeypatch: pytest.MonkeyPatch, name: str) -> None:
    monkeypatch.setenv(name, "")
    with pytest.raises(ValidationError, match=name):
        Settings()


def test_errors_do_not_show_a_wrong_key(monkeypatch: pytest.MonkeyPatch) -> None:
    def read_api_key(secret: str) -> None:
        monkeypatch.setenv("API_KEY", secret)
        Settings()

    checks: list[Callable[[str], object]] = [read_api_key, keys.PrivateKey, keys.DataKey]
    for check in checks:
        with pytest.raises(ValueError) as error:
            check("too short")
        assert "too short" not in str(error.value)
