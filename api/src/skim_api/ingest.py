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
