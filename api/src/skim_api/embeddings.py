"""Voyage AI embeddings wrapper (voyage-3, 1024-dim)."""
from typing import Literal
import voyageai
from skim_api.config import get_settings


MODEL = "voyage-3"
EMBED_DIM = 1024
BATCH_SIZE = 128  # voyage-3 hard cap is 128 inputs per call


def _make_client() -> voyageai.Client:
    return voyageai.Client(api_key=get_settings().voyage_api_key)


_client = _make_client()


def embed_texts(
    texts: list[str], *, input_type: Literal["document", "query"]
) -> list[list[float]]:
    """Embed a batch of texts. Chunks into API-safe batches internally.

    input_type: 'document' when embedding stored chunks, 'query' when embedding
    a user question. Voyage embeds these into slightly different subspaces
    optimized for retrieval quality.
    """
    if not texts:
        return []
    out: list[list[float]] = []
    for i in range(0, len(texts), BATCH_SIZE):
        batch = texts[i : i + BATCH_SIZE]
        resp = _client.embed(batch, model=MODEL, input_type=input_type)
        out.extend(resp.embeddings)
    return out
