"""Redis-backed semantic similarity cache using Vertex AI embeddings."""

from typing import Optional
import logfire
from redisvl.extensions.llmcache import SemanticCache

from autointel.core.settings import get_platform_config
from autointel.knowledge.embedder import get_embedding_client


class VectorResponseCache:
    """Caches and resolves semantically equivalent queries in Redis/Memorystore."""

    SIMILARITY_THRESHOLD = 0.15
    EMBEDDING_DIMS = 768

    def __init__(self) -> None:
        self._cfg = get_platform_config()
        self._backend: Optional[SemanticCache] = None
        self._bootstrap()

    def _bootstrap(self) -> None:
        if self._cfg.standalone_mode or not self._cfg.redis_endpoint:
            logfire.info("Semantic cache disabled (standalone mode or missing Redis endpoint)")
            return

        redis_uri = f"redis://{self._cfg.redis_endpoint}:{self._cfg.redis_port}"
        try:
            candidate = SemanticCache(
                name="autointel_semantic_cache",
                prefix="autointel_vec",
                redis_url=redis_uri,
                distance_threshold=self.SIMILARITY_THRESHOLD,
            )
            candidate.index.create(dims=self.EMBEDDING_DIMS, overwrite=False)
            self._backend = candidate
            logfire.info(f"Semantic cache active at {self._cfg.redis_endpoint}")
        except Exception as exc:
            logfire.warning(f"Redis semantic index unavailable ({exc}); caching disabled")
            self._backend = None

    def lookup(self, prompt_text: str) -> Optional[str]:
        """Return a cached response when an embedding match exists within threshold."""
        if self._backend is None:
            return None

        with logfire.span("Cache: Semantic Lookup", prompt=prompt_text):
            try:
                vector = get_embedding_client().encode_query(prompt_text)
                matches = self._backend.check(vector=vector)
                if matches:
                    logfire.info("Semantic cache hit")
                    return matches[0].get("response")
                return None
            except Exception as exc:
                logfire.warning(f"Semantic cache lookup error: {exc}")
                return None

    def store_entry(self, prompt_text: str, answer_text: str) -> None:
        """Persist a verified prompt-response pair along with its vector representation."""
        if self._backend is None or not answer_text:
            return

        try:
            vector = get_embedding_client().encode_query(prompt_text)
            self._backend.store(
                prompt=prompt_text,
                response=answer_text,
                vector=vector,
            )
            logfire.info("Stored response in semantic cache")
        except Exception as exc:
            logfire.warning(f"Semantic cache store error: {exc}")


_cache_singleton = VectorResponseCache()


def get_response_cache() -> VectorResponseCache:
    """Return the shared VectorResponseCache instance."""
    return _cache_singleton
