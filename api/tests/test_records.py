import asyncio
import secrets
from concurrent.futures import ThreadPoolExecutor

import pytest
from anyio.abc import TaskStatus
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import keys
from app.database import engine
from app.main import app
from tests.browser import encrypt, save, search, send

NATIONAL_ID = "1234567890121"
OTHER_NATIONAL_ID = "3100600445635"


async def hold(lock: str, count: int, *, task_status: TaskStatus[None]) -> None:
    """Hold a lock of the database until this many requests wait."""
    waiting = text("SELECT count(*) FROM pg_locks WHERE NOT granted")
    async with asyncio.timeout(10), engine.connect() as connection:
        await connection.execute(text(lock))
        task_status.started()
        while (await connection.execute(waiting)).scalar_one() < count:  # noqa: ASYNC110
            await asyncio.sleep(0.01)


def test_finds_a_saved_id(client: TestClient) -> None:
    assert search(client, NATIONAL_ID) is None

    saved = save(client, NATIONAL_ID)

    assert saved["created"]
    assert search(client, NATIONAL_ID) == saved["record"]
    assert search(client, OTHER_NATIONAL_ID) is None


@pytest.mark.parametrize("same_id", ["1-2345-67890-12-1", " 1 2345 67890 12 1 ", "๑๒๓๔๕๖๗๘๙๐๑๒๑"])
def test_saves_an_id_only_once(client: TestClient, same_id: str) -> None:
    first = save(client, NATIONAL_ID)
    assert save(client, same_id) == first | {"created": False}
    assert search(client, same_id) == first["record"]


def test_saves_an_id_only_once_for_requests_at_the_same_time(client: TestClient) -> None:
    public_key = client.get("/api/public-key").json()
    messages = [encrypt(NATIONAL_ID, "save", public_key) for _ in range(5)]
    assert client.portal
    # Nobody can save while somebody holds this one
    lock = "LOCK TABLE records IN SHARE MODE"
    held, _ = client.portal.start_task(hold, lock, len(messages))
    with ThreadPoolExecutor(len(messages)) as threads:
        responses = threads.map(lambda message: client.post("/api/records", json=message), messages)
        results = [response.json() for response in responses]
    held.result()

    assert sum(result["created"] for result in results) == 1
    assert len({result["record"]["id"] for result in results}) == 1


@pytest.mark.parametrize("position", [0, 1])
def test_waits_for_a_server_with_another_first_key(
    client: TestClient, monkeypatch: pytest.MonkeyPatch, position: int
) -> None:
    """While the servers get a new key, some of them still save with the old one."""
    monkeypatch.setattr(keys, "data_keys", [keys.DataKey(secrets.token_hex(32)), *keys.data_keys])
    number = int.from_bytes(keys.data_keys[position].index(NATIONAL_ID)[:8], signed=True)
    assert client.portal
    held, _ = client.portal.start_task(hold, f"SELECT pg_advisory_xact_lock({number})", 1)
    save(client, NATIONAL_ID)
    held.result()


def test_the_database_never_sees_the_id(client: TestClient) -> None:
    save(client, NATIONAL_ID)

    async def read_row() -> bytes:
        async with engine.connect() as connection:
            row = (await connection.execute(text("SELECT * FROM records"))).one()
        return b" ".join(
            value if isinstance(value, bytes) else str(value).encode() for value in row
        )

    assert client.portal
    assert NATIONAL_ID.encode() not in client.portal.call(read_row)


def test_a_message_works_for_one_purpose_only(client: TestClient) -> None:
    assert send(client, "/api/records", NATIONAL_ID, "search").status_code == 400
    assert send(client, "/api/records/search", NATIONAL_ID, "save").status_code == 400


@pytest.mark.parametrize("field", ["key_id", "encrypted_key", "iv", "encrypted_data"])
def test_every_broken_message_gets_the_same_answer(client: TestClient, field: str) -> None:
    public_key = client.get("/api/public-key").json()
    message = encrypt(NATIONAL_ID, "search", public_key)
    other_message = encrypt(OTHER_NATIONAL_ID, "search", public_key | {"key_id": "unknown"})

    response = client.post("/api/records/search", json=message | {field: other_message[field]})

    assert response.status_code == 400
    assert response.json() == {"detail": "The message cannot be decrypted"}


@pytest.mark.parametrize("national_id", ["", "123456789012", "1234567890122", "123456789012x"])
def test_refuses_an_id_that_is_not_valid(client: TestClient, national_id: str) -> None:
    response = send(client, "/api/records", national_id, "save")
    assert response.status_code == 422
    assert "Thai national ID" in response.json()["detail"]


def test_an_error_in_the_api_is_json_too(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fail(*_: object) -> None:
        raise OSError("The database does not answer")

    monkeypatch.setattr("app.main.find_record", fail)
    # Answers like the real server. The other client raises the error in the test.
    server = TestClient(app, headers=dict(client.headers), raise_server_exceptions=False)
    response = send(server, "/api/records/search", NATIONAL_ID, "search")
    assert response.status_code == 500
    assert response.json() == {"detail": "Something went wrong. Please try again later."}


@pytest.mark.parametrize(
    ("method", "path"),
    [("GET", "/api/public-key"), ("POST", "/api/records"), ("POST", "/api/records/search")],
)
def test_needs_the_api_key(client: TestClient, method: str, path: str) -> None:
    wrong_key = {"X-API-Key": secrets.token_hex(32)}
    assert client.request(method, path, json={}, headers=wrong_key).status_code == 401
    del client.headers["X-API-Key"]
    assert client.request(method, path, json={}).status_code == 401


def test_only_the_health_check_works_without_the_api_key(client: TestClient) -> None:
    del client.headers["X-API-Key"]
    paths = client.get("/openapi.json").json()["paths"]
    endpoints = [(path, endpoint) for path in paths for endpoint in paths[path].values()]
    assert [path for path, endpoint in endpoints if "security" not in endpoint] == ["/health"]
    assert client.get("/health").json() == {"status": "ok"}
