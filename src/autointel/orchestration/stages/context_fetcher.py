"""Stage 2: Two-stage dense vector retrieval and cross-encoder reranking."""

import logfire

from autointel.knowledge.cross_reranker import get_cross_reranker
from autointel.knowledge.vector_store import get_index_gateway
from autointel.orchestration.context import WorkflowContext


def fetch_knowledge_context(context: WorkflowContext) -> dict:
    """Retrieve top vector candidates from Qdrant and narrow them via FlashRank."""
    search_phrase = context["refined_intent"]
    index_gateway = get_index_gateway()
    reranker = get_cross_reranker()

    with logfire.span("Stage: Context Fetcher", query=search_phrase):
        raw_hits = index_gateway.search_similar(search_phrase, top_k=15)
        logfire.info(f"Dense retrieval returned {len(raw_hits)} candidate passages")

        candidate_bodies = [hit["passage"] for hit in raw_hits if hit.get("passage")]

        with logfire.span("Substage: Cross-Encoder Reranking"):
            ranked_bodies = reranker.rank_passages(
                query_text=search_phrase,
                candidate_texts=candidate_bodies,
                keep_top=5,
            )

        tagged_passages = [f"[EXCERPT]\n{body}" for body in ranked_bodies]

    return {
        "retrieved_passages": tagged_passages,
        "phase_label": f"Selected {len(tagged_passages)} grounded excerpts",
        "execution_trace": context["execution_trace"]
        + [f"Vector Candidates: {len(raw_hits)}", f"Reranked Excerpts: {len(tagged_passages)}"],
    }
