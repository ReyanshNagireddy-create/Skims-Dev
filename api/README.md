# Skim API

FastAPI backend for Skim's ingest + RAG.

## Local dev

```bash
cd api
cp .env.example .env  # fill in real values
uv sync
uv run pytest
uv run fastapi dev src/skim_api/main.py
```

Runs on http://localhost:8000.
