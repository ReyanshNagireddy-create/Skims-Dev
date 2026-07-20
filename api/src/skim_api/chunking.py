"""Chunk page-level text into embedding-sized units with page/offset metadata.

Uses a simple sentence-window splitter to keep dependencies light. When we
graduate to true semantic chunking (Voyage embedding-driven boundary detection),
this module's signature stays the same so callers don't change.
"""
from typing import TypedDict
import re


class Chunk(TypedDict):
    page_number: int
    text: str
    char_start: int
    char_end: int


# Rough token estimate: 1 token ≈ 4 chars of English.
_CHARS_PER_TOKEN = 4
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def chunk_pages(
    pages: list[dict], *, target_tokens: int = 512, overlap_ratio: float = 0.15
) -> list[Chunk]:
    """Split pages into overlapping ~target_tokens chunks, preserving page + char offsets."""
    if not pages:
        return []

    target_chars = target_tokens * _CHARS_PER_TOKEN
    overlap_chars = int(target_chars * overlap_ratio)
    chunks: list[Chunk] = []

    for page in pages:
        text: str = page["text"]
        page_num: int = page["page_number"]
        if not text.strip():
            continue

        # Group sentences until we exceed target_chars, then emit a chunk and slide back by overlap.
        sentences = _SENTENCE_SPLIT.split(text)
        cursor = 0
        buffer = ""
        buffer_start = 0

        for sent in sentences:
            if not sent:
                continue
            # locate this sentence in the original text starting at cursor
            idx = text.find(sent, cursor)
            if idx < 0:
                idx = cursor
            if not buffer:
                buffer_start = idx
            buffer = text[buffer_start : idx + len(sent)]
            cursor = idx + len(sent)

            if len(buffer) >= target_chars:
                chunks.append(
                    Chunk(
                        page_number=page_num,
                        text=buffer.strip(),
                        char_start=buffer_start,
                        char_end=buffer_start + len(buffer),
                    )
                )
                # slide start forward, keeping overlap_chars of tail
                new_start = max(buffer_start + len(buffer) - overlap_chars, buffer_start + 1)
                buffer_start = new_start
                buffer = text[new_start:cursor]

        # flush remaining
        if buffer.strip():
            chunks.append(
                Chunk(
                    page_number=page_num,
                    text=buffer.strip(),
                    char_start=buffer_start,
                    char_end=buffer_start + len(buffer),
                )
            )

    return chunks
