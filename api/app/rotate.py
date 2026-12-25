"""Encrypts all records of old keys again with the newest one: python -m app.rotate"""

import asyncio

from cryptography.exceptions import InvalidTag
from sqlalchemy import select

from app import keys
from app.database import Record, SessionLocal, engine

BATCH_SIZE = 1000


async def rotate() -> int:
    """Return the number of changed records. The API can keep running."""
    newest_key = keys.data_keys[0]
    keys_by_id = {key.id: key for key in keys.data_keys}
    query = select(Record).where(Record.key_id != newest_key.id).limit(BATCH_SIZE)
    total = 0
    while True:
        async with SessionLocal.begin() as session:
            records = (await session.scalars(query.with_for_update())).all()
            for record in records:
                if record.key_id not in keys_by_id:
                    raise RuntimeError(f"DATA_KEYS does not have the key {record.key_id}")
                old_key = keys_by_id[record.key_id]
                try:
                    national_id = old_key.decrypt(record.encrypted_id, record.search_index)
                except InvalidTag:
                    raise RuntimeError(f"Somebody changed record {record.id}") from None
                record.key_id = newest_key.id
                record.encrypted_id = newest_key.encrypt(national_id)
                record.search_index = newest_key.index(national_id)
        if not records:
            return total
        total += len(records)


async def main() -> None:
    total = await rotate()
    await engine.dispose()
    print(f"{total} records changed. All records now use the first key in DATA_KEYS.")


if __name__ == "__main__":
    asyncio.run(main())
