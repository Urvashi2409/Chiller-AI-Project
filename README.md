# Chiller AI backend

Chiller AI is a FastAPI modular monolith for session-based portal access and ingestion from the Physics Layer, BMS gateways, technicians, and Open-Meteo. It targets 200 chillers at one reading per chiller every ten minutes, about 28,800 readings per day or 10.5 million per year. The API and scheduler use the same application code and PostgreSQL database.

## Run locally

Install Docker with Compose. Copy the example environment file and fill in `POSTGRES_PASSWORD` and `INGESTION_SECRET` with distinct random values. Generate each value with `openssl rand -hex 32`. The default Compose database URL uses the hex password directly. Set `DATABASE_URL` explicitly if using a password that requires URL encoding.

```sh
cp .env.example .env
docker compose up --build -d
docker compose logs migrate
docker compose exec api python -m scripts.create_admin
docker compose exec -T api python -m scripts.seed_data > /tmp/chiller-reading.json
```

Compose starts a persistent TimescaleDB database and runs `alembic upgrade head` in the migration service before starting the API and scheduler. To apply migrations manually, run `docker compose run --rm migrate`. Start the scheduler with `docker compose up -d scheduler` and inspect it with `docker compose logs scheduler`. The scheduler runs weather collection every 15 minutes, transmission monitoring every five minutes, and expired session cleanup every 24 hours. Run one scheduler replica. APScheduler prevents overlap within that process and PostgreSQL advisory locks prevent concurrent executions across processes, including a manual weather refresh.

Open [Swagger UI](http://localhost:8000/docs) or access [API readiness](http://localhost:8000/api/v1/health/ready). Status codes and validation errors use a consistent shape, for example `{"error":{"code":"CHILLER_NOT_FOUND","message":"The requested chiller does not exist."}}`.

For Python-only development against an existing TimescaleDB database, install Python 3.12+, create a virtual environment, and run `pip install -r requirements.txt`. Set `DATABASE_URL` to an asyncpg URL, then run `alembic upgrade head`, `python -m scripts.create_admin`, and `uvicorn app.main:app --no-access-log`. Run `python -m app.scheduler.main` in a second process.

## Architecture

Requests pass through FastAPI views, business services, and repositories to async SQLAlchemy and asyncpg. Pydantic defines request and response contracts. PostgreSQL stores session hashes and all application data. The scheduler uses a separate process and reusable async HTTPX client. Alembic migrations create the extensions, schema and seven hypertables. Uvicorn runs the API, and Pytest covers application behavior and TimescaleDB integration.

```text
.
├── app/
│   ├── main.py
│   ├── core/            Shared constants, settings, database, security, logging, errors
│   ├── models/          SQLAlchemy table definitions
│   │   ├── regular/
│   │   └── hypertables/
│   ├── schemas/         Pydantic contracts
│   ├── views/           Authentication, management, health, and ingestion routers
│   │   └── ingestion/
│   ├── services/        Configuration, quality monitoring, and business logic
│   │   ├── auth/
│   │   └── ingestion/
│   ├── repositories/   SQL queries and persistence
│   ├── integrations/  Open-Meteo client
│   └── scheduler/     APScheduler process and job entry points
├── migrations/        Alembic environment and schema revisions
├── scripts/           Administrator bootstrap and sample assets
├── tests/             HTTP, database, and provider tests
├── .dockerignore
├── .env.example
├── .gitignore
├── alembic.ini
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

The six regular tables are `users`, `user_sessions`, `sites`, `chillers`, `manufacturer_alarm_codes`, and `energy_tariffs`. Tariffs use an exclusion constraint with half-open effective windows per site. Asset status uses `ACTIVE` or `INACTIVE`. Operational state comes from telemetry. PATCH requests soft-deactivate master records. The seven hypertables are `chiller_readings`, `weather_readings`, `controller_events`, `human_action_events`, `fault_verification_events`, `configuration_events`, and `data_quality_events`. Foreign keys from event hypertables to regular tables are enforced in PostgreSQL. The fault verification service checks the full controller event key and matching chiller because TimescaleDB restricts foreign keys between hypertables. Historical readings retain their original site after a chiller moves.

## API reference

Paths are relative to `/api/v1`. List requests accept `limit` (1–200, default 50) and `offset` (default 0).

| Method | Path | Access |
| --- | --- | --- |
| POST | `/auth/login` | Allowed origin and credentials |
| GET | `/auth/me` | Session |
| POST | `/auth/logout` | Session and CSRF |
| GET, POST | `/users` | Admin |
| GET, PATCH | `/users/{user_id}` | Admin |
| GET, POST | `/sites` | Session for reads, admin for writes |
| GET, PATCH | `/sites/{site_id}` | Session for reads, admin for writes |
| GET, POST | `/chillers` | Session for reads, admin for writes |
| GET, PATCH | `/chillers/{chiller_id}` | Session for reads, admin for writes |
| POST | `/ingestion/chiller-readings` | Machine secret |
| POST | `/ingestion/chiller-readings/batch` | Machine secret |
| POST | `/ingestion/controller-events` | Machine secret |
| POST | `/chillers/{chiller_id}/actions` | Admin or technician |
| POST | `/chillers/{chiller_id}/fault-verifications` | Admin or technician |
| POST | `/ingestion/weather/refresh` | Admin |
| GET | `/health` | Public liveness |
| GET | `/health/ready` | Public database readiness |

## Authentication

Login normalizes email addresses, verifies Argon2id credentials in a bounded worker pool, and checks the account is active. The server stores only a SHA-256 hash of the session token and delivers the original in an HttpOnly cookie. Production requires Secure cookies. Cookies use SameSite=Lax and Path=/. Browser writes require an exact allowed Origin and the session-bound `X-CSRF-Token` returned by login or `/auth/me`. Login itself also requires an allowed Origin. Logout, password changes, and account deactivation revoke sessions. All authenticated roles can read the asset registry.

For local API testing, store a login request body in a temporary private file using your bootstrap email and password, then run the following. Remove the private login file and cookie jar when finished.

```sh
curl -sS -c /tmp/chiller.cookies \
  -H 'Origin: http://localhost:8000' -H 'Content-Type: application/json' \
  --data-binary @/tmp/chiller-login.json http://localhost:8000/api/v1/auth/login
curl -sS -b /tmp/chiller.cookies http://localhost:8000/api/v1/auth/me
curl -sS -b /tmp/chiller.cookies \
  -H 'Origin: http://localhost:8000' -H "X-CSRF-Token: ${CHILLER_CSRF}" \
  -X POST http://localhost:8000/api/v1/auth/logout
```

Set `CHILLER_CSRF` to the token from the login or me response. Login throttling is in-process and keyed by request IP, with ten attempts per minute per worker. Before a public production rollout with multiple workers, enforce a shared limit at the ingress, configure trusted reverse proxies, and add password recovery and MFA.

## Ingestion contracts

Machine requests require `X-Ingestion-Secret`. Enable these routes by configuring a nonempty secret. Use an offset-aware ISO 8601 timestamp and keep the original timestamp on retry. The database session uses UTC. Future timestamps beyond the configured skew are rejected. Historical backfills are accepted. The service acknowledges writes after commit.

```sh
curl -sS -H "X-Ingestion-Secret: ${INGESTION_SECRET}" \
  -H 'Content-Type: application/json' --data-binary @/tmp/chiller-reading.json \
  http://localhost:8000/api/v1/ingestion/chiller-readings
```

A first insert returns HTTP 201 and a response such as `{"status":"success","chiller_id":"b410f46c-fda4-4161-b44e-6a028b172882","timestamp":"2026-12-15T10:00:00Z","quality_status":"VALID","duplicate":false}`. Batch bodies use `{"readings":[...]}`. A structurally invalid record rejects the entire batch with 422. A request above the configured limit returns 413 when within the request schema ceiling of 500. A missing or inactive asset rejects the batch. Exact retries return `duplicate: true`, with HTTP 200 when the entire submission is an exact retry. Conflicting data under an existing key returns 409, rolls back every new reading in that submission, and records a deduplicated conflict issue separately. Intra-batch disagreement returns 409 before any insert. The first receipt timestamp and site association remain authoritative for exact retries.

Chiller fields are provisional and nullable except for the asset ID and event timestamp. Example values assume inlet/outlet temperatures `tei`, `teo`, `tci`, `tco` in °C. Confirm the temperature basis with the Physics Layer, including discharge, suction, oil, delta temperatures and setpoints. Power and cooling load are labeled kW, energy kWh, capacity tons of refrigeration, efficiency kW/TR, COP dimensionless, load percentage %, runtime hours, voltage V, and current A. Pressure units and basis for `pre`, `prc` and `oil_pressure`, flow units for `fwe` and `fwc`, and speed units await the producer contract. No conversions or recalculations are performed. A missing Physics Layer version or empty measurement payload produces a partial reading. Negative cumulative energy or runtime produces a suspect reading and quality event. Operating anomalies remain operational data.

Controller events accept `ALARM`, `COMMAND`, `EXECUTION`, or `STATE_CHANGE`. They require `source`, `source_event_id`, `chiller_id`, and `timestamp`. The service derives an event UUID from the source identity and uses it with the original timestamp for idempotency. A changed timestamp creates a distinct record, so gateways must persist the source timestamp. The BMS transport and vendor-specific event mapping are pending. The API only records controller information.

Human actions use a client-generated event UUID, an action UUID for grouping related entries, and a stable timestamp. Supply `action_type` and `status` for each entry. `performed_by` defaults to the logged-in user and may reference another known user. The session always sets `recorded_by` and `verified_by`. A fault verification can reference the event UUID and timestamp returned by the controller endpoint. Verified faults require a confirmed fault name.

Weather and air quality use separate source keys. Weather uses the provider's current timestamp, and air quality uses its latest hourly slot at or before the refresh. Provider values are modeled conditions. Units are °C, relative humidity %, hPa, km/h, wind direction degrees, visibility m, precipitation mm, and pollutant concentrations μg/m³. Missing data stays null. Dust storm status remains null pending a provider contract. Repeated source timestamps keep the first stored row. Provider revisions do not overwrite it. The refresh result reports failed fetches independently and the next poll retries them. Review the Open-Meteo usage terms before commercial rollout. [Weather API](https://open-meteo.com/en/docs) · [Air Quality API](https://open-meteo.com/en/docs/air-quality-api)

Transmission monitoring compares the latest recorded timestamp, or the asset creation time for an asset without readings, to the asset interval plus grace. An ongoing outage produces one open issue. When a fresh reading resumes transmission, a resolution event reuses the issue ID. The monitor does not infer that earlier gaps were filled.

## Settings

| Variable | Default or purpose |
| --- | --- |
| `APP_ENV` | `production` in code, `development` in the example |
| `DATABASE_URL` | PostgreSQL asyncpg URL, derived by Compose when blank |
| `POSTGRES_PASSWORD` | Required by Compose for local PostgreSQL |
| `SESSION_EXPIRY_HOURS` | 8 |
| `COOKIE_SECURE` | true in code, false in the development example |
| `ALLOWED_ORIGINS` | Comma-separated exact origins |
| `INGESTION_SECRET` | Empty disables machine access |
| `DB_POOL_SIZE`, `DB_MAX_OVERFLOW` | 10 and 5 per API worker |
| `BATCH_LIMIT`, `FUTURE_SKEW_SECONDS` | 500 and 300 |
| `WEATHER_INTERVAL_MINUTES`, `WEATHER_STALE_MINUTES` | 15 and 90 |
| `WEATHER_CONCURRENCY` | 4 provider requests at a time |
| `DATA_QUALITY_INTERVAL_MINUTES`, `DATA_QUALITY_GRACE_MINUTES` | 5 and 5 |

## Test

Integration tests require a dedicated database whose name ends in `_test`. They truncate its application tables between cases. Never point the test suite at shared or production data.

```sh
docker compose exec db createdb -U chiller chiller_test
docker compose run --rm --no-deps --entrypoint sh api -c '
  export DATABASE_URL="${DATABASE_URL%/*}/chiller_test"
  alembic upgrade head &&
  TEST_DATABASE_URL="$DATABASE_URL" python -m pytest -q
'
```

Without `TEST_DATABASE_URL`, database-independent tests run and integration cases are skipped. Tests mock Open-Meteo. Run a separate load test before relying on the latency targets (p95 10 ms for session validation, 100 ms for single ingestion, 500 ms for 200-reading batches and 500 ms for login). Those are engineering targets, including concurrent portal and 200-request ingestion bursts. No cloud resources are required for local use.
# Chiller-AI-Project
