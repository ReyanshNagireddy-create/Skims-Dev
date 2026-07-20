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
