"""Vertex AI dense embedding client with batched encoding support."""

from typing import List, Optional
import vertexai
from vertexai.language_models import TextEmbeddingModel
from autointel.core.settings import get_platform_config


class VertexEmbeddingClient:
    """Wraps Vertex AI text-embedding-004 with lazy initialization and batching."""

    DEFAULT_BATCH_LIMIT = 50
    EMBEDDING_MODEL_ID = "text-embedding-004"

    def __init__(self) -> None:
        self._model: Optional[TextEmbeddingModel] = None

    def _load_model(self) -> TextEmbeddingModel:
        if self._model is None:
            cfg = get_platform_config()
            vertexai.init(project=cfg.gcp_project_id, location=cfg.gcp_region)
            self._model = TextEmbeddingModel.from_pretrained(self.EMBEDDING_MODEL_ID)
        return self._model

    def encode_query(self, query_text: str) -> List[float]:
        """Generate a dense embedding vector for a single search query."""
        model = self._load_model()
        vectors = model.get_embeddings([query_text])
        return vectors[0].values

    def encode_documents(self, passages: List[str]) -> List[List[float]]:
        """Generate dense embedding vectors for a corpus batch."""
        if not passages:
            return []

        model = self._load_model()
        collected: List[List[float]] = []

        for offset in range(0, len(passages), self.DEFAULT_BATCH_LIMIT):
            slice_batch = passages[offset : offset + self.DEFAULT_BATCH_LIMIT]
            response_batch = model.get_embeddings(slice_batch)
            collected.extend(item.values for item in response_batch)

        return collected


_embedding_singleton = VertexEmbeddingClient()


def get_embedding_client() -> VertexEmbeddingClient:
    """Return the shared VertexEmbeddingClient instance."""
    return _embedding_singleton
