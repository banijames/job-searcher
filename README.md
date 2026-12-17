# Job Searcher

Polls company career boards (Greenhouse, Lever), filters new postings by your rules,
and emails you a digest of links. Dedupes with a unique `(source, external_id)` key.

## Quick start (local, SQLite)
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # add Gmail + App Password (optional: without it, digests print to console)
python -m app.main run --baseline   # first run: mark everything currently open as seen
python -m app.main run              # later runs: only new matching jobs are emailed
python -m app.main serve            # repeat every INTERVAL_MINUTES
pytest
```

## Docker (Postgres)
```bash
docker compose up -d --build
```

## Customize
- `config/filters.yaml`: keywords, locations, max age, experience cap
- `config/companies.yaml`: which company boards to watch (verify each slug in a browser)
- New platform: subclass `Source` in `app/sources/`, register it in `app/sources/__init__.py`

## Next steps
Aggregator API source (e.g. Adzuna), custom career-page adapters, Alembic migrations,
FastAPI endpoints for managing filters, Next.js dashboard.
