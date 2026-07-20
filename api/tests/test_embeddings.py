from unittest.mock import MagicMock, patch
from skim_api.embeddings import embed_texts, EMBED_DIM


@patch("skim_api.embeddings._client")
def test_embed_texts_returns_one_vector_per_input(mock_client):
    mock_client.embed.return_value = MagicMock(
        embeddings=[[0.1] * EMBED_DIM, [0.2] * EMBED_DIM]
    )
    vectors = embed_texts(["hello", "world"], input_type="document")
    assert len(vectors) == 2
    assert all(len(v) == EMBED_DIM for v in vectors)


@patch("skim_api.embeddings._client")
def test_embed_texts_empty_input_returns_empty_without_api_call(mock_client):
    assert embed_texts([], input_type="document") == []
    mock_client.embed.assert_not_called()


@patch("skim_api.embeddings._client")
def test_embed_texts_batches_large_inputs(mock_client):
    mock_client.embed.return_value = MagicMock(
        embeddings=[[0.1] * EMBED_DIM for _ in range(128)]
    )
    _ = embed_texts([f"t{i}" for i in range(300)], input_type="document")
    # 300 items with batch size 128 → 3 calls
    assert mock_client.embed.call_count == 3
