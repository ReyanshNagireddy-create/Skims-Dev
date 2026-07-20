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
