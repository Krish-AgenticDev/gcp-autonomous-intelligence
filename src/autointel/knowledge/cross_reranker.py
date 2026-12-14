"""Local ONNX cross-encoder reranker backed by FlashRank."""

import time
from typing import List, Optional
import logfire
from flashrank import Ranker, RerankRequest


class OnnxCrossEncoderReranker:
    """Re-scores initial vector candidates using a quantized local cross-encoder."""

    CACHE_DIRECTORY = "/tmp/autointel_onnx_cache"

    def __init__(self) -> None:
        self._engine: Optional[Ranker] = None

    def _acquire_engine(self) -> Ranker:
        if self._engine is None:
            logfire.info("Loading local ONNX cross-encoder model")
            try:
                self._engine = Ranker(cache_dir=self.CACHE_DIRECTORY)
            except Exception:
                self._engine = Ranker()
        return self._engine

    def rank_passages(
        self, query_text: str, candidate_texts: List[str], keep_top: int = 5
    ) -> List[str]:
        """Score and sort candidate passages jointly against the user query."""
        if not candidate_texts:
            return []

        started_at = time.perf_counter()
        logfire.info(f"Cross-encoding {len(candidate_texts)} candidate passages")

        try:
            engine = self._acquire_engine()
            formatted_candidates = [
                {"id": idx, "text": text} for idx, text in enumerate(candidate_texts)
            ]
            rerank_req = RerankRequest(query=query_text, passages=formatted_candidates)
            scored_items = engine.rerank(rerank_req)

            prioritized = [item["text"] for item in scored_items[:keep_top]]
            elapsed_ms = (time.perf_counter() - started_at) * 1000
            peak_score = scored_items[0]["score"] if scored_items else 0.0
            logfire.info(
                f"Reranking finished in {elapsed_ms:.1f}ms (top relevance: {peak_score:.4f})"
            )
            return prioritized
        except Exception as exc:
            logfire.error(f"Cross-encoder reranking degraded; using dense order: {exc}")
            return candidate_texts[:keep_top]


_reranker_singleton = OnnxCrossEncoderReranker()


def get_cross_reranker() -> OnnxCrossEncoderReranker:
    """Return the shared OnnxCrossEncoderReranker instance."""
    return _reranker_singleton
