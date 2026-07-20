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
