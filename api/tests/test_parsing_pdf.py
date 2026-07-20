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
