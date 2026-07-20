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
