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
