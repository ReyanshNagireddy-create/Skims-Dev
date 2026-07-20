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
