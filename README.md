# GuardStack · JobGuard

JobGuard helps job seekers cut through scam and ghost postings and find real fits.
It ingests public job postings from Greenhouse and Lever and stores them alongside
validated resume evidence (an "experience bank") in PostgreSQL + pgvector,
the foundation for fit scoring, scam detection and grounded resume tailoring.

**Status:** Phase 0 complete: ingestion, experience bank, CLI.

## Setup
```bash
docker compose up -d                       # Postgres + pgvector
uv sync                                    # install dependencies
cp .env.example .env                       # then fill in DATABASE_URL
docker exec -i guardstack-db psql -U guard -d guardstack < sql/01_init.sql
```

## Usage
```bash
uv run jobguard ingest greenhouse scaleai   # any Greenhouse board token
uv run jobguard ingest lever deleteme       # any Lever company name
uv run jobguard load-bank tests/fixtures/banks/priya.yaml   # sample bank
uv run jobguard stats
```
`load-bank` defaults to `experience/bank.yaml` (private, gitignored).

## Tests
```bash
uv run pytest       # DB integration tests skip if Postgres isn't running
```

## Stack
Python 3.12 · Pydantic · Typer · httpx · PostgreSQL + pgvector · Docker · pytest · Ruff

## Roadmap
- [x] Phase 0: ingestion, experience bank, CLI
- [ ] Phase 1: embeddings, fit scoring, eval set
- [ ] Phase 2: fine-tuned scam classifier
- [ ] Phase 3: agent pipeline
- [ ] Phase 4: prompt-injection guard
- [ ] Phase 5: deployment, CI