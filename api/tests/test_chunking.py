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
