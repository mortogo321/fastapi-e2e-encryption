# FastAPI E2E Encryption

[![CI](https://github.com/mortogo321/fastapi-e2e-encryption/actions/workflows/ci.yml/badge.svg)](https://github.com/mortogo321/fastapi-e2e-encryption/actions/workflows/ci.yml)
[![Python 3.15](https://img.shields.io/badge/python-3.15-blue.svg)](https://www.python.org/downloads/)
[![Bun 1.5](https://img.shields.io/badge/bun-1.5-f472b6.svg)](https://bun.sh/)
[![PostgreSQL 19](https://img.shields.io/badge/postgresql-19-336791.svg)](https://www.postgresql.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Encrypts a national ID in the browser, so that nothing on the way to the API can read it. The API
saves it encrypted in PostgreSQL, and can still search for it.

Built with FastAPI, Bun, Hono and TypeScript. The example uses Thai national IDs.

## Architecture

```mermaid
flowchart LR
    browser(["Browser<br>encrypts the ID"]) -->|":3000"| web["Bun and Hono<br>page, adds the API key"]
    web -->|encrypted ID| api["FastAPI<br>decrypts and checks the ID"]
    api <-->|encrypted with another key| db[("PostgreSQL")]
```

- **On the way:** the browser encrypts the ID with a new AES-256-GCM key, and that key with the
  public RSA key of the API (3072 bits, OAEP). The server of the page passes both on, and cannot
  read them.
- **One purpose:** a message is either for saving or for searching. The API refuses it for the other
  one.
- **In the database:** the API encrypts the ID again, with a key that the database does not have. A
  copy of the database alone shows no IDs.
- **Search:** each record also has a code for its ID (HMAC-SHA-256). Only the API can calculate it,
  and it is always the same for the same ID. So the API finds a record without decrypting the
  others.

## Quick start

Needs Docker 25 or newer with Compose, `make` and `openssl`.

```bash
make up      # create the keys, build and start everything
```

Open http://localhost:3000, save the ID `1-2345-67890-12-1`, and search for it. The page also shows
what left your browser.

`make down` stops everything and keeps the records. The keys are in `.env`. Keep a copy of this file
in a safe place, because nobody can read the records without it.

## Use it in your own page

[encrypt.ts](web/src/encrypt.ts) needs no other packages:

```ts
import { encrypt } from "./encrypt";

const publicKey = await (await fetch("/api/public-key")).json();
const message = await encrypt("1-2345-67890-12-1", "search", publicKey);
const response = await fetch("/api/records/search", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(message),
});
const { record } = await response.json(); // { id, created_at }, or null
```

For another kind of data, change `parse_national_id` in [national_id.py](api/app/national_id.py). It
checks the text, and must return the same result for every way to write it. Otherwise a search does
not find it. [logs.py](api/app/logs.py) has the pattern of what the log must hide.

## API

All endpoints except the health check need the API key in the header `X-API-Key`. The server of the
page adds it, so the browser never gets it.

| Endpoint | What it does |
|---|---|
| `GET /api/public-key` | Returns the newest public key. It can change, so get it for every message. |
| `POST /api/records` | Saves an ID. `created` is `false` if there already is a record with this ID. |
| `POST /api/records/search` | Returns the `record` with this ID, or `null` |
| `GET /health` | Shows that the API is running |

Docker Compose opens no port for the API. With `make api`, there is interactive documentation at
http://localhost:8000/docs.

Errors are JSON with a `detail` field:

| Status | Reason |
|---|---|
| 400 | The message cannot be decrypted. It is damaged, for the other purpose, or for a key that is gone. |
| 401 | The API key is missing or wrong |
| 413 | The message is longer than 10,000 bytes. From the server of the page. |
| 422 | The ID is not valid, or a part of the message is missing |
| 500 | Something in the API does not work, for example the database. The log has the reason. |
| 502 | The API does not answer. From the server of the page. |

## Settings

The first `make up` writes the first four of these to `.env`, with random values. They have no
default, and nothing starts without them. The others are optional lines in the same file. The deploy
job in [ci.yml](.github/workflows/ci.yml) fills them from the variables and secrets of the GitHub
repository.

| Variable | Default | Meaning |
|---|---|---|
| `API_KEY` | | The server of the page shows it to the API. At least 32 characters. |
| `PRIVATE_KEYS` | | Decrypt what the browsers send. RSA keys, as DER in base64. |
| `DATA_KEYS` | | Encrypt the records. 64 hexadecimal digits each. |
| `POSTGRES_PASSWORD` | | Docker Compose creates the database with it when it first starts. To change it later, first change it in the database, with `ALTER USER`. |
| `POSTGRES_DB`, `POSTGRES_USER` | `encryption` for both | Database and user. Docker Compose creates them when it first starts. |
| `POSTGRES_HOST`, `POSTGRES_PORT` | `localhost`, `5432` | Address of PostgreSQL. In Docker Compose, the default host is its own container, and the port is the one on your computer. |
| `LOG_LEVEL` | `INFO` | How much the API writes to the log, for example `WARNING` |

### Change a key

`PRIVATE_KEYS` and `DATA_KEYS` can have more than one key, with commas between them. The first one
is the newest, and encrypts. The others can still decrypt.

1. Create a new key, and put it in front of the old one in `.env`, for example `DATA_KEYS=new,old`:

   ```bash
   # For DATA_KEYS
   openssl rand -hex 32

   # For PRIVATE_KEYS
   openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -outform DER | openssl base64 -A
   ```

2. Run `make up`. After a change of `DATA_KEYS`, also run `make rotate`. It encrypts the old records
   again with the new key, while the API keeps running.
3. Remove the old key from `.env`, and run `make up` again.

The API does not start if a record needs a key that is missing. If more than one server runs the
API, first put the new key at the end on all of them, and then in front.

There is only one `API_KEY`. Put a new one in its place, and run `make up`.

## Good to know

- **There is no login.** Everyone who can open the page can save and search IDs, so Docker Compose
  opens the ports on your own computer only. Add a login to [app.ts](web/src/app.ts) before you put
  the page online.
- **You still need HTTPS.** Browsers only encrypt on pages with HTTPS, or on `localhost`. And
  whoever can change the page can read what people type into it. That includes its server: it cannot
  read the messages, but the code that encrypts them comes from there.
- **Keep `DATA_KEYS` away from copies of the database.** Together, they show all IDs.
- **Change `PRIVATE_KEYS` from time to time.** Somebody who copies messages today, and gets the
  private key later, can read them.
- **A copied message works again.** Nobody can read it without the private key, but whoever sends it
  a second time sees the answer. It contains no ID, only the number and the time of the record.
- **The log hides national IDs.** If one still gets into a log, see
  [incident-response.md](docs/incident-response.md).

## Development

Needs [uv](https://docs.astral.sh/uv/), [Bun](https://bun.sh/), Docker, `make` and `openssl`.

```bash
make setup    # install Python 3.15 and the dependencies
make api      # the API on port 8000, restarts after a change
make web      # in a second terminal: the page on http://localhost:3000
make lint     # Ruff, mypy, Biome and TypeScript
make test     # starts PostgreSQL
make smoke    # checks a stack started with make up
```

`make web` uses the same port as `make up`, so stop that one first with `make down`.

```
api/app/
  main.py          Endpoints
  messages.py      Decrypts what the browser sends
  national_id.py   Checks the IDs
  keys.py          Private keys and data keys
  database.py      The table with the records
  rotate.py        Encrypts the records again after a change of the key
  logs.py          Hides national IDs in the log
web/
  src/encrypt.ts   Encrypts in the browser
  src/app.ts       Serves the page, and passes its requests on to the API
  src/page/        The page
  tests/smoke.ts   Uses the running site like the page does
```

The tests use a real PostgreSQL, with a database and keys of their own. CI also builds the images,
starts them, saves an ID, changes the data key, and finds the ID again.

## Upgrading from version 1

- **The IDs in a database of version 1 are not safe.** The key of each record is in the same row, so
  everyone with a copy of the database can read them. Treat old backups like a list of plain IDs.
- **Do not use its keys and passwords again.** They are in the public Git history.
- Stop version 1 with its files in `docker/` before you update, because both use the same ports.
- Version 2 starts with a new database, and cannot read the old records. Save the IDs again.
- `make up` replaces the files in `docker/` and the `.env` files of the environments.
- The endpoints have new names: `/secure/submit` is `/api/records`, `/secure/search` is
  `/api/records/search`, and `/secure/public-key` is `/api/public-key`. The search now needs an
  encrypted ID, too.
- `PRIVATE_KEYS` and `DATA_KEYS` replace `RSA_PRIVATE_KEY`, `RSA_PUBLIC_KEY` and `HMAC_SECRET_KEY`.
  `API_KEY` replaces `api_keys.json`. `DATABASE_URL` and `CORS_ORIGINS` are gone.

## License

MIT, see [LICENSE](LICENSE).
