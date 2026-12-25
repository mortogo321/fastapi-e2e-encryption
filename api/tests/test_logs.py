import logging
import subprocess
import sys

import pytest

from app.logs import SafeFormatter

# What uvicorn writes for a request, and for an error that the app does not handle
WRITE_LOGS = """
import logging
import uvicorn
uvicorn.Config("app.main:app").load()
logging.getLogger("uvicorn.access").info('"GET /%s HTTP/1.1" 404', "1-2345-67890-12-1")
logging.getLogger("app").info("A value without a place in the text", "1234567890121")
try:
    raise ValueError("1234567890121 is wrong")
except ValueError:
    logging.getLogger("uvicorn.error").exception("Exception in ASGI application")
"""


def write(message: str) -> str:
    return SafeFormatter().format(logging.makeLogRecord({"msg": message}))


@pytest.mark.parametrize(
    "national_id",
    [
        "1234567890121",
        "1-2345-67890-12-1",
        "1  2345 67890\t12 1",
        "1%202345%2067890%2012%201",
        "1+2345+67890+12+1",
        "๑๒๓๔๕๖๗๘๙๐๑๒๑",
        # The date must not hide only the first digits
        "2026-12-26 1-2345-67890-12-1",
    ],
)
def test_hides_national_ids(national_id: str) -> None:
    assert write(f"ID{national_id}, {national_id}") == "ID[hidden number], [hidden number]"


@pytest.mark.parametrize(
    "text",
    ["127.0.0.1:52345", "2026-12-26 01:24:49.572", "record 01234567-8901-7234-8567-890123456789"],
)
def test_shows_other_numbers(text: str) -> None:
    assert write(text) == text


def test_hides_national_ids_in_everything_that_the_server_logs() -> None:
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-c", WRITE_LOGS], capture_output=True, text=True, check=True
    )
    assert '"GET /[hidden number] HTTP/1.1" 404' in result.stderr
    assert "ValueError: [hidden number] is wrong" in result.stderr
    assert "1234567890121" not in result.stderr
