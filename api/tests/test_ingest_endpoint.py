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
