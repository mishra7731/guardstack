# GuardStack
uv monorepo. JobGuard (job-posting scam/fit copilot) now; ClaimGuard later reuses `guardstack.core`.

## Commands

Uses `uv` (Python 3.12) and a Dockerized Postgres.

```bash
docker compose up -d                                   # Postgres + pgvector (container: guardstack-db)
uv sync                                                # install deps incl. dev group
docker exec -i guardstack-db psql -U guard -d guardstack < sql/01_init.sql   # create tables

uv run pytest                                          # all tests
uv run pytest tests/test_ingest.py::test_name          # single test
uv run ruff check . && uv run ruff format .            # lint (rules: E, F, I) / format

uv run jobguard ingest greenhouse <board-token>
uv run jobguard ingest lever <company>
uv run jobguard load-bank [path]                       # default experience/bank.yaml (gitignored, private)
uv run jobguard stats
```

`guardstack.config.Settings()` is instantiated at import time and requires `DATABASE_URL` (from `.env`, see `.env.example`), so even unit tests need it set. `tests/test_db_integrations.py` skips itself when Postgres is unreachable and rolls back its writes.

## Layout
- src/guardstack/core/: domain-agnostic, shared with ClaimGuard. Must not import jobguard.
- src/guardstack/jobguard/: ingest/, models.py, bank.py, datasets.py, cli.py
- sql/NN_*.sql: ordered migrations. Never edit an applied one; add a new file.
- docs/field-mapping.md: update whenever a parser changes.

## Conventions
- Posting IDs are always `source:company:external_id`; models validate it and upserts rely on it.
- A model field change must be made together in: the pydantic model, the SQL migration, and the column lists in db.py.
- Ingest parsers are pure (raw -> model); network I/O only in fetch_raw. A bad job is skipped and logged; the batch continues.
- The bank loader is all-or-nothing on purpose: it collects every error and loads nothing if any item is invalid. Do not change either behavior to match the other.
- DB writes are idempotent upserts (ON CONFLICT).
- Config only via guardstack.config. Never read os.environ directly; never print secrets.
- Type hints everywhere; pydantic models at boundaries.

## Testing
- Every behavior change ships with a test.
- Use saved JSON samples in tests/fixtures/, never live network calls.
- Use fake DB connections in unit tests; real DB only in integration tests.
- Test the CLI with Typer's CliRunner and monkeypatch.

## Known gotcha
- Settings() runs at import time, so DATABASE_URL must be set even for unit tests. (Planned fix: cached get_settings().)

## Working agreement
The author writes core logic by hand. In these files, explain, review and propose. Do NOT implement unless explicitly asked:
- core/text.py, jobguard/sections.py (cleaning, requirement splitting)
- core/embeddings.py
- jobguard/fit.py, jobguard/eval/
You may: write and extend tests and fixtures, CLI wiring, draft migrations for review, docs.
- Ask before any edit or command; explain what and why first.
- Finish every task by running ruff and pytest and reporting the results.
- Do not commit or push. Never read or edit .env.