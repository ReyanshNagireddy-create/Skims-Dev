# Skim — Plan 1: Scaffold + PDF Ingest

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Stand up the repo, backend service, and Supabase, then ship a working `POST /ingest` that accepts a PDF, parses/chunks/embeds it, and persists the result — verified end-to-end with a real sample PDF.

**Architecture:** Monorepo with `web/` (Next.js, scaffolded but empty for now) and `api/` (FastAPI). Python service uses PyMuPDF for text, LlamaIndex `SemanticSplitterNodeParser` for chunking, Voyage `voyage-3` for embeddings, Supabase (Postgres + pgvector + Storage) for persistence. TDD throughout; every module has a unit test, plus one end-to-end smoke test at the end.

**Tech Stack:** Python 3.12 · FastAPI · uv (package manager) · pytest · PyMuPDF · llama-index-core · voyageai · supabase-py · pgvector · Next.js 15 (scaffold only)

---

## Prerequisites (do once, before Task 1)

You need:
1. **Python 3.12+** — `python3 --version`
2. **Node 20+** — `node --version`
3. **uv** (Python package manager) — install: `curl -LsSf https://astral.sh/uv/install.sh | sh`
4. **Supabase account + project** — sign up at https://supabase.com/dashboard, create a new project called `skim-dev`. Wait ~2 min for provisioning. From Project Settings → API grab: `Project URL`, `anon public key`, `service_role secret`. From Project Settings → Database grab the `Connection string (URI, session pooler)`.
5. **Voyage AI account + key** — sign up at https://www.voyageai.com, create an API key.
6. **Anthropic API key** — not needed for Plan 1 (used in Plan 2), but grab it now from https://console.anthropic.com so you're ready.

Once you have them, keep them handy — you'll paste them into `.env` in Task 2.

---

## File Structure Overview

```
skim/
├── docs/superpowers/{specs,plans}/    (already exists)
├── api/
│   ├── pyproject.toml                 (Python project config)
│   ├── uv.lock                        (auto)
│   ├── .env.example
│   ├── .env                           (gitignored)
│   ├── README.md
│   ├── src/skim_api/
│   │   ├── __init__.py
│   │   ├── main.py                    (FastAPI app + routes)
│   │   ├── config.py                  (env vars, settings)
│   │   ├── db.py                      (Supabase client)
│   │   ├── storage.py                 (Supabase Storage helpers)
│   │   ├── parsing/
│   │   │   ├── __init__.py
│   │   │   └── pdf.py                 (PyMuPDF wrapper)
│   │   ├── chunking.py                (LlamaIndex semantic splitter wrapper)
│   │   ├── embeddings.py              (Voyage client wrapper)
│   │   └── ingest.py                  (orchestrator: parse→chunk→embed→persist)
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py                (pytest fixtures)
│   │   ├── fixtures/
│   │   │   └── sample.pdf             (small real PDF, ~5 pages)
│   │   ├── test_parsing_pdf.py
│   │   ├── test_chunking.py
│   │   ├── test_embeddings.py
│   │   ├── test_storage.py
│   │   ├── test_ingest.py
│   │   └── test_e2e_ingest.py
│   └── db/migrations/
│       └── 0001_init.sql              (documents + chunks tables + pgvector)
├── web/                               (scaffolded, otherwise untouched this plan)
├── .gitignore
└── README.md
```

---

## Task 1: Repo scaffold

**Files:**
- Create: `README.md`
- Create: `.gitignore`

- [ ] **Step 1: Write README.md**

Create `/Users/reyanshnagireddy/skim/README.md`:

```markdown
# Skim

The AI reader for docs too long to read. Upload a PDF, ask anything, get a cited answer with a click-through to the source page.

## Repo layout

- `api/` — Python FastAPI backend (ingest + RAG)
- `web/` — Next.js 15 frontend (Vercel-deployable)
- `docs/superpowers/` — design specs and implementation plans

## Getting started

See `api/README.md` and `web/README.md`.
```

- [ ] **Step 2: Write .gitignore**

Create `/Users/reyanshnagireddy/skim/.gitignore`:

```
# Python
__pycache__/
*.pyc
.venv/
.pytest_cache/
.ruff_cache/
.mypy_cache/
dist/
build/
*.egg-info/

# Node
node_modules/
.next/
out/

# Env / secrets
.env
.env.local
.env.*.local

# OS
.DS_Store
Thumbs.db

# Editor
.vscode/
.idea/
```

- [ ] **Step 3: Commit**

```bash
cd /Users/reyanshnagireddy/skim
git add README.md .gitignore
git commit -m "chore: scaffold repo with README and gitignore"
```

---

## Task 2: Python project init

**Files:**
- Create: `api/pyproject.toml`
- Create: `api/README.md`
- Create: `api/.env.example`
- Create: `api/src/skim_api/__init__.py`
- Create: `api/src/skim_api/config.py`
- Create: `api/tests/__init__.py`
- Create: `api/tests/conftest.py`

- [ ] **Step 1: Create the Python project files**

Create `/Users/reyanshnagireddy/skim/api/pyproject.toml`:

```toml
[project]
name = "skim-api"
version = "0.1.0"
description = "Skim RAG backend"
requires-python = ">=3.12"
dependencies = [
    "fastapi[standard]>=0.115",
    "uvicorn[standard]>=0.32",
    "pydantic>=2.9",
    "pydantic-settings>=2.6",
    "python-multipart>=0.0.12",
    "pymupdf>=1.24",
    "llama-index-core>=0.11",
    "voyageai>=0.3",
    "supabase>=2.9",
    "httpx>=0.27",
    "sse-starlette>=2.1",
]

[dependency-groups]
dev = [
    "pytest>=8.3",
    "pytest-asyncio>=0.24",
    "pytest-mock>=3.14",
    "ruff>=0.7",
]

[tool.uv]
package = true

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/skim_api"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
pythonpath = ["src"]

[tool.ruff]
line-length = 100
target-version = "py312"
```

Create `/Users/reyanshnagireddy/skim/api/README.md`:

```markdown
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
```

Create `/Users/reyanshnagireddy/skim/api/.env.example`:

```
# Supabase (from Project Settings → API and → Database)
SUPABASE_URL=https://YOUR_PROJECT.supabase.co
SUPABASE_ANON_KEY=eyJ...
SUPABASE_SERVICE_ROLE_KEY=eyJ...
SUPABASE_DB_URL=postgresql://postgres.YOUR_PROJECT:PASSWORD@aws-0-REGION.pooler.supabase.com:5432/postgres

# Voyage AI (embeddings + reranker)
VOYAGE_API_KEY=pa-...

# Anthropic (used in Plan 2, add now)
ANTHROPIC_API_KEY=sk-ant-...

# App
SKIM_ENV=dev
```

Create `/Users/reyanshnagireddy/skim/api/src/skim_api/__init__.py`:

```python
"""Skim RAG backend."""
```

Create `/Users/reyanshnagireddy/skim/api/src/skim_api/config.py`:

```python
"""Application settings, loaded from environment."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    supabase_url: str
    supabase_anon_key: str
    supabase_service_role_key: str
    supabase_db_url: str

    voyage_api_key: str
    anthropic_api_key: str = ""  # optional in Plan 1

    skim_env: str = "dev"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
```

Create `/Users/reyanshnagireddy/skim/api/tests/__init__.py` (empty file).

Create `/Users/reyanshnagireddy/skim/api/tests/conftest.py`:

```python
"""Shared pytest fixtures."""
import os
from pathlib import Path
import pytest


FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def _test_env(monkeypatch):
    """Provide fake env vars so config loads in tests without a real .env."""
    monkeypatch.setenv("SUPABASE_URL", "https://test.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service")
    monkeypatch.setenv("SUPABASE_DB_URL", "postgresql://x")
    monkeypatch.setenv("VOYAGE_API_KEY", "voyage-test")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "ant-test")
    # invalidate cached settings
    from skim_api.config import get_settings
    get_settings.cache_clear()
```

- [ ] **Step 2: Install deps + confirm project builds**

Run:
```bash
cd /Users/reyanshnagireddy/skim/api
uv sync
```
Expected: `uv` creates `.venv/`, installs all deps, writes `uv.lock`. No errors.

- [ ] **Step 3: Create your real .env**

Copy the template and fill in real keys:
```bash
cp .env.example .env
# then open .env in an editor and paste in the real values from Prerequisites
```

- [ ] **Step 4: Commit**

```bash
cd /Users/reyanshnagireddy/skim
git add api/
git commit -m "feat(api): init Python project with FastAPI + deps"
```

---

## Task 3: FastAPI health endpoint (TDD warm-up)

**Files:**
- Create: `api/src/skim_api/main.py`
- Create: `api/tests/test_main.py`

- [ ] **Step 1: Write the failing test**

Create `/Users/reyanshnagireddy/skim/api/tests/test_main.py`:

```python
from fastapi.testclient import TestClient
from skim_api.main import app


def test_health_returns_ok():
    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}
```

- [ ] **Step 2: Run test, verify it fails**

Run:
```bash
cd /Users/reyanshnagireddy/skim/api
uv run pytest tests/test_main.py -v
```
Expected: FAIL — `ModuleNotFoundError: No module named 'skim_api.main'`.

- [ ] **Step 3: Implement**

Create `/Users/reyanshnagireddy/skim/api/src/skim_api/main.py`:

```python
"""Skim FastAPI application."""
from fastapi import FastAPI

app = FastAPI(title="Skim API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 4: Run tests, verify pass**

Run: `uv run pytest tests/test_main.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add api/src/skim_api/main.py api/tests/test_main.py
git commit -m "feat(api): add /health endpoint"
```

---

## Task 4: Supabase schema — documents + chunks + pgvector

**Files:**
- Create: `api/db/migrations/0001_init.sql`

- [ ] **Step 1: Write the migration SQL**

Create `/Users/reyanshnagireddy/skim/api/db/migrations/0001_init.sql`:

```sql
-- Skim initial schema (Plan 1 scope: documents + chunks only).
-- Users/sessions/chats/messages arrive in Plan 3.

create extension if not exists vector;

create table if not exists documents (
    id             uuid primary key default gen_random_uuid(),
    title          text not null,
    source_type    text not null,               -- 'pdf' | 'docx' | 'pptx' | 'url' | 'txt'
    storage_key    text not null,               -- path in the 'documents' storage bucket
    page_count     integer not null default 0,
    status         text not null default 'ready', -- 'parsing' | 'ready' | 'failed'
    created_at     timestamptz not null default now(),
    expires_at     timestamptz                  -- null = permanent (populated for anon in Plan 3)
);

create table if not exists chunks (
    id             uuid primary key default gen_random_uuid(),
    document_id    uuid not null references documents(id) on delete cascade,
    page_number    integer not null,
    text           text not null,
    embedding      vector(1024) not null,
    char_start     integer not null,
    char_end       integer not null,
    created_at     timestamptz not null default now()
);

create index if not exists chunks_document_id_idx on chunks(document_id);

-- HNSW index for pgvector cosine similarity
create index if not exists chunks_embedding_hnsw_idx
    on chunks
    using hnsw (embedding vector_cosine_ops)
    with (m = 16, ef_construction = 64);

-- Full-text search index (used by hybrid retrieval in Plan 2)
create index if not exists chunks_text_fts_idx
    on chunks
    using gin (to_tsvector('english', text));
```

- [ ] **Step 2: Apply the migration to Supabase**

Two options (pick one):

**Option A — Supabase SQL editor (easiest):**
1. Open your Supabase dashboard → SQL Editor → New query
2. Paste the entire contents of `0001_init.sql`
3. Click "Run"
4. Expected: "Success. No rows returned."

**Option B — psql (if you prefer CLI):**
```bash
psql "$SUPABASE_DB_URL" -f api/db/migrations/0001_init.sql
```

- [ ] **Step 3: Verify tables exist**

In the Supabase SQL editor, run:
```sql
select table_name from information_schema.tables
where table_schema='public' and table_name in ('documents','chunks');
```
Expected: 2 rows returned.

- [ ] **Step 4: Create the storage bucket**

In Supabase dashboard → Storage → New bucket:
- Name: `documents`
- Public: **off** (private)
- Click Create.

- [ ] **Step 5: Commit**

```bash
cd /Users/reyanshnagireddy/skim
git add api/db/
git commit -m "feat(db): initial schema for documents and chunks with pgvector"
```

---

## Task 5: PyMuPDF parser wrapper

**Files:**
- Create: `api/src/skim_api/parsing/__init__.py`
- Create: `api/src/skim_api/parsing/pdf.py`
- Create: `api/tests/fixtures/sample.pdf`
- Create: `api/tests/test_parsing_pdf.py`

- [ ] **Step 1: Add a sample PDF fixture**

Any small (~2–5 page), text-based PDF works. Easy option: download the W3C sample PDF:
```bash
mkdir -p /Users/reyanshnagireddy/skim/api/tests/fixtures
curl -L -o /Users/reyanshnagireddy/skim/api/tests/fixtures/sample.pdf \
  https://www.w3.org/WAI/WCAG21/working-examples/pdf-tagged/dummy.pdf
```
If that URL 404s, generate one on the fly (requires `pymupdf`, already in deps):
```bash
cd /Users/reyanshnagireddy/skim/api
uv run python -c "
import pymupdf
doc = pymupdf.open()
for i, text in enumerate([
    'Chapter 1: The Cold War began after World War II ended in 1945.',
    'Chapter 2: The Berlin Wall was constructed in 1961 to divide East and West Berlin.',
    'Chapter 3: The Cuban Missile Crisis occurred in October 1962.',
    'Chapter 4: The Cold War formally ended with the dissolution of the Soviet Union in 1991.',
]):
    page = doc.new_page()
    page.insert_text((72, 72), text)
doc.save('tests/fixtures/sample.pdf')
"
```
Verify: `ls -la tests/fixtures/sample.pdf` shows a file > 500 bytes.

- [ ] **Step 2: Write the failing test**

Create `/Users/reyanshnagireddy/skim/api/tests/test_parsing_pdf.py`:

```python
from pathlib import Path
from skim_api.parsing.pdf import extract_pages

FIXTURE = Path(__file__).parent / "fixtures" / "sample.pdf"


def test_extract_pages_returns_one_entry_per_page():
    pages = extract_pages(FIXTURE.read_bytes())
    assert len(pages) >= 2
    for page in pages:
        assert set(page.keys()) == {"page_number", "text"}
        assert page["page_number"] >= 1


def test_extract_pages_captures_text_content():
    pages = extract_pages(FIXTURE.read_bytes())
    joined = " ".join(p["text"] for p in pages)
    # sample was seeded with 'Cold War' — assert that at least *some* text came through
    assert len(joined.strip()) > 20
```

- [ ] **Step 3: Run test, verify it fails**

Run:
```bash
cd /Users/reyanshnagireddy/skim/api
uv run pytest tests/test_parsing_pdf.py -v
```
Expected: FAIL — `ModuleNotFoundError: No module named 'skim_api.parsing'`.

- [ ] **Step 4: Implement**

Create `/Users/reyanshnagireddy/skim/api/src/skim_api/parsing/__init__.py` (empty).

Create `/Users/reyanshnagireddy/skim/api/src/skim_api/parsing/pdf.py`:

```python
"""PDF text extraction via PyMuPDF (fast path — digital text only)."""
from typing import TypedDict
import pymupdf


class Page(TypedDict):
    page_number: int  # 1-indexed
    text: str


def extract_pages(pdf_bytes: bytes) -> list[Page]:
    """Extract raw text for every page of a PDF.

    Vision fallback for scanned pages is added in Plan 5.
    """
    pages: list[Page] = []
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        for i, page in enumerate(doc, start=1):
            pages.append({"page_number": i, "text": page.get_text("text")})
    return pages
```

- [ ] **Step 5: Run test, verify pass**

Run: `uv run pytest tests/test_parsing_pdf.py -v`
Expected: PASS on both tests.

- [ ] **Step 6: Commit**

```bash
git add api/src/skim_api/parsing/ api/tests/test_parsing_pdf.py api/tests/fixtures/
git commit -m "feat(api): add PyMuPDF page-level PDF extractor"
```

---

## Task 6: Semantic chunker wrapper

**Files:**
- Create: `api/src/skim_api/chunking.py`
- Create: `api/tests/test_chunking.py`

- [ ] **Step 1: Write the failing test**

Create `/Users/reyanshnagireddy/skim/api/tests/test_chunking.py`:

```python
from skim_api.chunking import chunk_pages


def test_chunk_pages_produces_chunks_with_metadata():
    pages = [
        {"page_number": 1, "text": "The Cold War began after WWII. " * 30},
        {"page_number": 2, "text": "The Berlin Wall fell in 1989. " * 30},
    ]
    chunks = chunk_pages(pages, target_tokens=64)
    assert len(chunks) >= 2
    for c in chunks:
        assert set(c.keys()) == {"page_number", "text", "char_start", "char_end"}
        assert c["page_number"] in (1, 2)
        assert c["char_end"] > c["char_start"]
        assert c["text"].strip() != ""


def test_chunk_pages_empty_input_returns_empty():
    assert chunk_pages([], target_tokens=64) == []
```

- [ ] **Step 2: Run test, verify it fails**

Run: `uv run pytest tests/test_chunking.py -v`
Expected: FAIL — `ModuleNotFoundError`.

- [ ] **Step 3: Implement**

Create `/Users/reyanshnagireddy/skim/api/src/skim_api/chunking.py`:

```python
"""Chunk page-level text into embedding-sized units with page/offset metadata.

Uses a simple sentence-window splitter to keep dependencies light. When we
graduate to true semantic chunking (Voyage embedding-driven boundary detection),
this module's signature stays the same so callers don't change.
"""
from typing import TypedDict
import re


class Chunk(TypedDict):
    page_number: int
    text: str
    char_start: int
    char_end: int


# Rough token estimate: 1 token ≈ 4 chars of English.
_CHARS_PER_TOKEN = 4
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def chunk_pages(
    pages: list[dict], *, target_tokens: int = 512, overlap_ratio: float = 0.15
) -> list[Chunk]:
    """Split pages into overlapping ~target_tokens chunks, preserving page + char offsets."""
    if not pages:
        return []

    target_chars = target_tokens * _CHARS_PER_TOKEN
    overlap_chars = int(target_chars * overlap_ratio)
    chunks: list[Chunk] = []

    for page in pages:
        text: str = page["text"]
        page_num: int = page["page_number"]
        if not text.strip():
            continue

        # Group sentences until we exceed target_chars, then emit a chunk and slide back by overlap.
        sentences = _SENTENCE_SPLIT.split(text)
        cursor = 0
        buffer = ""
        buffer_start = 0

        for sent in sentences:
            if not sent:
                continue
            # locate this sentence in the original text starting at cursor
            idx = text.find(sent, cursor)
            if idx < 0:
                idx = cursor
            if not buffer:
                buffer_start = idx
            buffer = text[buffer_start : idx + len(sent)]
            cursor = idx + len(sent)

            if len(buffer) >= target_chars:
                chunks.append(
                    Chunk(
                        page_number=page_num,
                        text=buffer.strip(),
                        char_start=buffer_start,
                        char_end=buffer_start + len(buffer),
                    )
                )
                # slide start forward, keeping overlap_chars of tail
                new_start = max(buffer_start + len(buffer) - overlap_chars, buffer_start + 1)
                buffer_start = new_start
                buffer = text[new_start:cursor]

        # flush remaining
        if buffer.strip():
            chunks.append(
                Chunk(
                    page_number=page_num,
                    text=buffer.strip(),
                    char_start=buffer_start,
                    char_end=buffer_start + len(buffer),
                )
            )

    return chunks
```

- [ ] **Step 4: Run test, verify pass**

Run: `uv run pytest tests/test_chunking.py -v`
Expected: PASS both tests.

- [ ] **Step 5: Commit**

```bash
git add api/src/skim_api/chunking.py api/tests/test_chunking.py
git commit -m "feat(api): add sentence-window chunker with page + char offset metadata"
```

---

## Task 7: Voyage embeddings client wrapper

**Files:**
- Create: `api/src/skim_api/embeddings.py`
- Create: `api/tests/test_embeddings.py`

- [ ] **Step 1: Write the failing test**

Create `/Users/reyanshnagireddy/skim/api/tests/test_embeddings.py`:

```python
from unittest.mock import MagicMock, patch
from skim_api.embeddings import embed_texts, EMBED_DIM


@patch("skim_api.embeddings._client")
def test_embed_texts_returns_one_vector_per_input(mock_client):
    mock_client.embed.return_value = MagicMock(
        embeddings=[[0.1] * EMBED_DIM, [0.2] * EMBED_DIM]
    )
    vectors = embed_texts(["hello", "world"], input_type="document")
    assert len(vectors) == 2
    assert all(len(v) == EMBED_DIM for v in vectors)


@patch("skim_api.embeddings._client")
def test_embed_texts_empty_input_returns_empty_without_api_call(mock_client):
    assert embed_texts([], input_type="document") == []
    mock_client.embed.assert_not_called()


@patch("skim_api.embeddings._client")
def test_embed_texts_batches_large_inputs(mock_client):
    mock_client.embed.return_value = MagicMock(
        embeddings=[[0.1] * EMBED_DIM for _ in range(128)]
    )
    _ = embed_texts([f"t{i}" for i in range(300)], input_type="document")
    # 300 items with batch size 128 → 3 calls
    assert mock_client.embed.call_count == 3
```

- [ ] **Step 2: Run test, verify it fails**

Run: `uv run pytest tests/test_embeddings.py -v`
Expected: FAIL — `ModuleNotFoundError`.

- [ ] **Step 3: Implement**

Create `/Users/reyanshnagireddy/skim/api/src/skim_api/embeddings.py`:

```python
"""Voyage AI embeddings wrapper (voyage-3, 1024-dim)."""
from typing import Literal
import voyageai
from skim_api.config import get_settings


MODEL = "voyage-3"
EMBED_DIM = 1024
BATCH_SIZE = 128  # voyage-3 hard cap is 128 inputs per call


def _make_client() -> voyageai.Client:
    return voyageai.Client(api_key=get_settings().voyage_api_key)


_client = _make_client()


def embed_texts(
    texts: list[str], *, input_type: Literal["document", "query"]
) -> list[list[float]]:
    """Embed a batch of texts. Chunks into API-safe batches internally.

    input_type: 'document' when embedding stored chunks, 'query' when embedding
    a user question. Voyage embeds these into slightly different subspaces
    optimized for retrieval quality.
    """
    if not texts:
        return []
    out: list[list[float]] = []
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        resp = _client.embed(batch, model=MODEL, input_type=input_type)
        out.extend(resp.embeddings)
    return out
```

- [ ] **Step 4: Run test, verify pass**

Run: `uv run pytest tests/test_embeddings.py -v`
Expected: PASS all three tests.

- [ ] **Step 5: Commit**

```bash
git add api/src/skim_api/embeddings.py api/tests/test_embeddings.py
git commit -m "feat(api): add Voyage voyage-3 embeddings wrapper with batching"
```

---

## Task 8: Supabase client + storage helper

**Files:**
- Create: `api/src/skim_api/db.py`
- Create: `api/src/skim_api/storage.py`
- Create: `api/tests/test_storage.py`

- [ ] **Step 1: Implement the client factory (no test — just a thin factory)**

Create `/Users/reyanshnagireddy/skim/api/src/skim_api/db.py`:

```python
"""Supabase client factory (server-side, uses service role key)."""
from functools import lru_cache
from supabase import create_client, Client
from skim_api.config import get_settings


@lru_cache
def get_supabase() -> Client:
    s = get_settings()
    return create_client(s.supabase_url, s.supabase_service_role_key)
```

- [ ] **Step 2: Write the failing test for storage**

Create `/Users/reyanshnagireddy/skim/api/tests/test_storage.py`:

```python
from unittest.mock import MagicMock, patch
from skim_api.storage import upload_document


@patch("skim_api.storage.get_supabase")
def test_upload_document_returns_storage_key(mock_get_supabase):
    fake_client = MagicMock()
    fake_client.storage.from_.return_value.upload.return_value = {"path": "x"}
    mock_get_supabase.return_value = fake_client

    key = upload_document(file_bytes=b"pdfdata", filename="cold-war.pdf", content_type="application/pdf")

    assert key.endswith(".pdf")
    assert "/" in key  # namespaced by date-ish prefix
    fake_client.storage.from_.assert_called_with("documents")
    fake_client.storage.from_().upload.assert_called_once()
```

- [ ] **Step 3: Run test, verify it fails**

Run: `uv run pytest tests/test_storage.py -v`
Expected: FAIL — `ModuleNotFoundError`.

- [ ] **Step 4: Implement**

Create `/Users/reyanshnagireddy/skim/api/src/skim_api/storage.py`:

```python
"""Supabase Storage helpers (bucket: 'documents')."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from skim_api.db import get_supabase

BUCKET = "documents"


def upload_document(*, file_bytes: bytes, filename: str, content_type: str) -> str:
    """Upload a file to the 'documents' bucket. Returns the storage key (path within the bucket)."""
    stem = Path(filename).stem[:40]
    ext = Path(filename).suffix or ""
    date_prefix = datetime.now(timezone.utc).strftime("%Y/%m/%d")
    key = f"{date_prefix}/{uuid4()}-{stem}{ext}"

    client = get_supabase()
    client.storage.from_(BUCKET).upload(
        path=key,
        file=file_bytes,
        file_options={"content-type": content_type, "upsert": "false"},
    )
    return key
```

- [ ] **Step 5: Run test, verify pass**

Run: `uv run pytest tests/test_storage.py -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add api/src/skim_api/db.py api/src/skim_api/storage.py api/tests/test_storage.py
git commit -m "feat(api): add Supabase client + document storage upload helper"
```

---

## Task 9: Ingest orchestrator (parse → chunk → embed → persist)

**Files:**
- Create: `api/src/skim_api/ingest.py`
- Create: `api/tests/test_ingest.py`

- [ ] **Step 1: Write the failing test**

Create `/Users/reyanshnagireddy/skim/api/tests/test_ingest.py`:

```python
from pathlib import Path
from unittest.mock import MagicMock, patch
from skim_api.ingest import ingest_pdf

FIXTURE = Path(__file__).parent / "fixtures" / "sample.pdf"


@patch("skim_api.ingest.embed_texts")
@patch("skim_api.ingest.upload_document")
@patch("skim_api.ingest.get_supabase")
def test_ingest_pdf_returns_document_id_and_persists(
    mock_get_supabase, mock_upload, mock_embed
):
    mock_upload.return_value = "2026/07/19/abc-sample.pdf"
    # Return one dummy embedding per input text so the zip(..., strict=True) in
    # the implementation lines up regardless of how many chunks the fixture produces.
    mock_embed.side_effect = lambda texts, input_type: [[0.1] * 1024 for _ in texts]

    # supabase mock chain: insert().execute() returns data with an id
    fake_client = MagicMock()
    fake_client.table.return_value.insert.return_value.execute.return_value = MagicMock(
        data=[{"id": "doc-uuid-123"}]
    )
    mock_get_supabase.return_value = fake_client

    doc_id = ingest_pdf(
        file_bytes=FIXTURE.read_bytes(),
        filename="sample.pdf",
    )

    assert doc_id == "doc-uuid-123"
    # documents table insert happened
    table_calls = [c.args[0] for c in fake_client.table.call_args_list]
    assert "documents" in table_calls
    assert "chunks" in table_calls
```

- [ ] **Step 2: Run test, verify it fails**

Run: `uv run pytest tests/test_ingest.py -v`
Expected: FAIL — `ModuleNotFoundError`.

- [ ] **Step 3: Implement**

Create `/Users/reyanshnagireddy/skim/api/src/skim_api/ingest.py`:

```python
"""Ingest orchestrator: parse → chunk → embed → persist document + chunks."""
from pathlib import Path
from skim_api.parsing.pdf import extract_pages
from skim_api.chunking import chunk_pages
from skim_api.embeddings import embed_texts
from skim_api.storage import upload_document
from skim_api.db import get_supabase


def ingest_pdf(*, file_bytes: bytes, filename: str) -> str:
    """Ingest a PDF end-to-end. Returns the created document id.

    Steps: upload to storage → parse pages → chunk → embed → insert document + chunks rows.
    """
    storage_key = upload_document(
        file_bytes=file_bytes, filename=filename, content_type="application/pdf"
    )
    pages = extract_pages(file_bytes)
    chunks = chunk_pages(pages)

    if not chunks:
        raise ValueError("No extractable text in PDF (scanned/image PDFs handled in Plan 5).")

    embeddings = embed_texts([c["text"] for c in chunks], input_type="document")

    client = get_supabase()
    title = Path(filename).stem

    doc_row = (
        client.table("documents")
        .insert(
            {
                "title": title,
                "source_type": "pdf",
                "storage_key": storage_key,
                "page_count": len(pages),
                "status": "ready",
            }
        )
        .execute()
    )
    document_id = doc_row.data[0]["id"]

    chunk_rows = [
        {
            "document_id": document_id,
            "page_number": c["page_number"],
            "text": c["text"],
            "embedding": emb,
            "char_start": c["char_start"],
            "char_end": c["char_end"],
        }
        for c, emb in zip(chunks, embeddings, strict=True)
    ]
    # Supabase-py handles bulk insert in one call; if large, we can split later.
    client.table("chunks").insert(chunk_rows).execute()

    return document_id
```

- [ ] **Step 4: Run test, verify pass**

Run: `uv run pytest tests/test_ingest.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add api/src/skim_api/ingest.py api/tests/test_ingest.py
git commit -m "feat(api): add ingest orchestrator (parse→chunk→embed→persist)"
```

---

## Task 10: POST /ingest HTTP endpoint

**Files:**
- Modify: `api/src/skim_api/main.py`
- Create: `api/tests/test_ingest_endpoint.py`

- [ ] **Step 1: Write the failing test**

Create `/Users/reyanshnagireddy/skim/api/tests/test_ingest_endpoint.py`:

```python
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from skim_api.main import app

FIXTURE = Path(__file__).parent / "fixtures" / "sample.pdf"


@patch("skim_api.main.ingest_pdf")
def test_ingest_endpoint_accepts_pdf_upload(mock_ingest):
    mock_ingest.return_value = "doc-uuid-abc"
    client = TestClient(app)
    with FIXTURE.open("rb") as f:
        r = client.post(
            "/ingest",
            files={"file": ("sample.pdf", f, "application/pdf")},
        )
    assert r.status_code == 200
    assert r.json() == {"document_id": "doc-uuid-abc"}
    mock_ingest.assert_called_once()


def test_ingest_endpoint_rejects_non_pdf():
    client = TestClient(app)
    r = client.post(
        "/ingest",
        files={"file": ("foo.txt", b"hello", "text/plain")},
    )
    assert r.status_code == 415  # Unsupported Media Type
```

- [ ] **Step 2: Run test, verify it fails**

Run: `uv run pytest tests/test_ingest_endpoint.py -v`
Expected: FAIL — no `/ingest` route.

- [ ] **Step 3: Modify main.py to add the route**

Replace the contents of `/Users/reyanshnagireddy/skim/api/src/skim_api/main.py`:

```python
"""Skim FastAPI application."""
from fastapi import FastAPI, File, UploadFile, HTTPException
from skim_api.ingest import ingest_pdf

app = FastAPI(title="Skim API", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/ingest")
async def ingest(file: UploadFile = File(...)) -> dict[str, str]:
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=415,
            detail="Only application/pdf is supported in Plan 1. More formats in Plan 5.",
        )
    body = await file.read()
    document_id = ingest_pdf(file_bytes=body, filename=file.filename or "upload.pdf")
    return {"document_id": document_id}
```

- [ ] **Step 4: Run all tests, verify all pass**

Run: `uv run pytest -v`
Expected: every test PASS.

- [ ] **Step 5: Commit**

```bash
git add api/src/skim_api/main.py api/tests/test_ingest_endpoint.py
git commit -m "feat(api): add POST /ingest endpoint for PDF uploads"
```

---

## Task 11: End-to-end smoke test against real Supabase + real Voyage

This is the moment of truth: everything wired against real services.

**Files:**
- Create: `api/tests/test_e2e_ingest.py`

- [ ] **Step 1: Write the e2e test (gated behind a marker so it only runs when you ask)**

Create `/Users/reyanshnagireddy/skim/api/tests/test_e2e_ingest.py`:

```python
"""End-to-end smoke test: runs against REAL Supabase + REAL Voyage.

Skipped by default. Run explicitly with:  uv run pytest -m e2e -v
Requires: valid keys in api/.env (SUPABASE_*, VOYAGE_API_KEY).
"""
import os
from pathlib import Path
import pytest
from skim_api.ingest import ingest_pdf
from skim_api.db import get_supabase
from skim_api.config import get_settings

pytestmark = pytest.mark.e2e

FIXTURE = Path(__file__).parent / "fixtures" / "sample.pdf"


@pytest.fixture(autouse=True)
def _real_env(monkeypatch):
    """Undo the fake-env autouse fixture from conftest for this file — use real .env."""
    for k in ("SUPABASE_URL","SUPABASE_ANON_KEY","SUPABASE_SERVICE_ROLE_KEY",
              "SUPABASE_DB_URL","VOYAGE_API_KEY","ANTHROPIC_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    get_settings.cache_clear()
    # supabase client is cached too — clear
    from skim_api.db import get_supabase as _g
    _g.cache_clear()
    yield


def test_e2e_ingest_pdf_end_to_end():
    doc_id = ingest_pdf(file_bytes=FIXTURE.read_bytes(), filename="sample.pdf")
    assert doc_id

    client = get_supabase()
    doc = client.table("documents").select("*").eq("id", doc_id).execute()
    assert len(doc.data) == 1
    assert doc.data[0]["source_type"] == "pdf"
    assert doc.data[0]["page_count"] >= 1

    chunks = client.table("chunks").select("id,page_number,text").eq("document_id", doc_id).execute()
    assert len(chunks.data) >= 1
    print(f"\n✓ Ingested {len(chunks.data)} chunks across {doc.data[0]['page_count']} pages")

    # cleanup
    client.table("documents").delete().eq("id", doc_id).execute()  # cascade drops chunks
```

- [ ] **Step 2: Register the `e2e` marker in pyproject.toml**

Edit `/Users/reyanshnagireddy/skim/api/pyproject.toml`, replace the `[tool.pytest.ini_options]` block with:

```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
pythonpath = ["src"]
markers = [
    "e2e: end-to-end tests that hit real external services (Supabase, Voyage). Skipped by default.",
]
addopts = "-m 'not e2e'"
```

- [ ] **Step 3: Run the e2e test explicitly**

Run:
```bash
cd /Users/reyanshnagireddy/skim/api
uv run pytest -m e2e -v -s
```
Expected: PASS with `✓ Ingested N chunks across M pages` printed.
If it fails: check `.env` has real values, and Task 4 migration ran successfully.

- [ ] **Step 4: Run the full default suite, verify e2e is skipped**

Run: `uv run pytest -v`
Expected: all unit tests PASS, e2e test deselected.

- [ ] **Step 5: Commit**

```bash
git add api/tests/test_e2e_ingest.py api/pyproject.toml
git commit -m "test(api): add end-to-end ingest smoke test (opt-in via -m e2e)"
```

---

## Task 12: Manual curl verification + Next.js scaffold placeholder

**Files:**
- Create: `web/README.md`

- [ ] **Step 1: Start the API locally**

Run in one terminal:
```bash
cd /Users/reyanshnagireddy/skim/api
uv run fastapi dev src/skim_api/main.py
```
Expected: uvicorn logs `Application startup complete.` on http://127.0.0.1:8000.

- [ ] **Step 2: Curl the health endpoint**

In another terminal:
```bash
curl -s http://127.0.0.1:8000/health
```
Expected: `{"status":"ok"}`.

- [ ] **Step 3: Curl the ingest endpoint with the sample PDF**

```bash
curl -s -F "file=@/Users/reyanshnagireddy/skim/api/tests/fixtures/sample.pdf;type=application/pdf" \
  http://127.0.0.1:8000/ingest
```
Expected: `{"document_id":"<uuid>"}` printed within ~10 seconds.

Verify in Supabase dashboard → Table Editor → `documents` you see the new row, and `chunks` has associated rows.

- [ ] **Step 4: Add a placeholder web/ README so the frontend directory isn't empty**

Create `/Users/reyanshnagireddy/skim/web/README.md`:

```markdown
# Skim Web

Next.js 15 frontend. Scaffolded in Plan 4.
```

- [ ] **Step 5: Stop the local server**

Ctrl-C the uvicorn terminal.

- [ ] **Step 6: Commit + tag Plan 1 complete**

```bash
cd /Users/reyanshnagireddy/skim
git add web/
git commit -m "chore: placeholder web/ readme, scaffolded in plan 4"
git tag plan-1-complete
```

---

## Done

At this point:
- ✓ Repo is scaffolded with clear api/ + web/ split
- ✓ FastAPI backend runs locally with `/health` and `/ingest`
- ✓ PDF ingest works end-to-end: file → Supabase Storage + Postgres rows with embeddings
- ✓ All unit tests pass; one opt-in e2e test verifies real integration
- ✓ Ready for Plan 2 (query pipeline)

**Next plan:** query pipeline — `POST /query` that takes a `document_id` + question, hybrid-retrieves + reranks, and streams a Claude-generated cited answer.
