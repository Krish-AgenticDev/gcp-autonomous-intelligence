"""Qdrant Cloud vector index gateway for semantic search and upsert operations."""

from typing import Any, Dict, List, Optional
import logfire
from qdrant_client import QdrantClient
from qdrant_client.http import models as qdrant_models

from autointel.core.settings import get_platform_config
from autointel.knowledge.embedder import get_embedding_client


class QdrantIndexGateway:
    """Encapsulates vector collection provisioning, querying, and point upserts."""

    VECTOR_DIMENSIONS = 768

    def __init__(self) -> None:
        self._cfg = get_platform_config()
        self._client: Optional[QdrantClient] = None

    @property
    def client(self) -> QdrantClient:
        if self._client is None:
            self._client = QdrantClient(
                url=self._cfg.qdrant_endpoint,
                api_key=self._cfg.qdrant_api_key,
            )
        return self._client

    def ensure_collection(self, recreate: bool = False) -> None:
        """Create the target Qdrant collection if absent, or recreate when requested."""
        index_name = self._cfg.qdrant_index_name
        exists = self.client.collection_exists(index_name)

        if exists and recreate:
            self.client.delete_collection(collection_name=index_name)
            exists = False

        if not exists:
            self.client.create_collection(
                collection_name=index_name,
                vectors_config=qdrant_models.VectorParams(
                    size=self.VECTOR_DIMENSIONS,
                    distance=qdrant_models.Distance.COSINE,
                ),
            )
            logfire.info(f"Provisioned Qdrant collection '{index_name}'")

    def search_similar(self, query_text: str, top_k: int = 15) -> List[Dict[str, Any]]:
        """Execute cosine-similarity retrieval against the configured Qdrant index."""
        try:
            query_vector = get_embedding_client().encode_query(query_text)
            response = self.client.query_points(
                collection_name=self._cfg.qdrant_index_name,
                query=query_vector,
                limit=top_k,
                with_payload=True,
            )

            hits: List[Dict[str, Any]] = []
            for point in response.points:
                payload = point.payload or {}
                hits.append(
                    {
                        "passage": payload.get("body", ""),
                        "origin": payload.get("document_name", "unspecified"),
                        "tier": payload.get("corpus_tier", "general"),
                        "similarity": point.score,
                    }
                )
            return hits
        except Exception as exc:
            logfire.error(f"Qdrant similarity query failed: {exc}")
            return []

    def upsert_points(self, points: List[qdrant_models.PointStruct]) -> None:
        """Persist vectorized document segments into Qdrant."""
        if not points:
            return
        self.client.upsert(
            collection_name=self._cfg.qdrant_index_name,
            points=points,
        )
        logfire.info(f"Indexed {len(points)} vector segments into '{self._cfg.qdrant_index_name}'")


_index_gateway = QdrantIndexGateway()


def get_index_gateway() -> QdrantIndexGateway:
    """Return the shared QdrantIndexGateway instance."""
    return _index_gateway
