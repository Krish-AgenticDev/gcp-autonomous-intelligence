"""Compiled LangGraph state machine with hybrid PostgreSQL/RAM checkpointing."""

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph

from autointel.core.settings import get_platform_config
from autointel.orchestration.context import WorkflowContext
from autointel.orchestration.stages.answer_composer import compose_grounded_answer
from autointel.orchestration.stages.context_fetcher import fetch_knowledge_context
from autointel.orchestration.stages.intent_router import (
    DIRECT_DIALOGUE_TOKEN,
    evaluate_intent,
)


def _route_after_intent(context: WorkflowContext) -> str:
    """Direct conversational turns straight to composition; route technical turns to retrieval."""
    if context["refined_intent"] == DIRECT_DIALOGUE_TOKEN:
        return "answer_composer"
    return "context_fetcher"


def select_state_checkpointer() -> BaseCheckpointSaver:
    """Attach a Cloud SQL Postgres checkpointer in cloud mode or MemorySaver in standalone mode."""
    cfg = get_platform_config()

    if cfg.standalone_mode or not cfg.pg_instance_connection:
        print("[AutoIntel] Checkpointer initialized: In-Memory (Standalone)")
        return MemorySaver()

    try:
        from langgraph.checkpoint.postgres import PostgresSaver
        from psycopg_pool import ConnectionPool

        dsn = (
            f"postgresql://{cfg.pg_username}:{cfg.pg_password}@/{cfg.pg_database}"
            f"?host=/cloudsql/{cfg.pg_instance_connection}"
        )
        pg_pool = ConnectionPool(conninfo=dsn, max_size=10)
        with pg_pool.connection() as db_connection:
            PostgresSaver(db_connection).setup()

        print("[AutoIntel] Checkpointer initialized: Cloud SQL PostgreSQL Pool")
        pg_checkpointer = PostgresSaver(pg_pool)
        return pg_checkpointer
    except Exception as exc:
        print(f"[AutoIntel] PostgreSQL checkpointer unavailable ({exc}); using MemorySaver")
        return MemorySaver()


def compile_cognitive_graph():
    """Assemble and compile the cognitive LangGraph state machine."""
    graph_builder = StateGraph(WorkflowContext)

    graph_builder.add_node("intent_router", evaluate_intent)
    graph_builder.add_node("context_fetcher", fetch_knowledge_context)
    graph_builder.add_node("answer_composer", compose_grounded_answer)

    graph_builder.set_entry_point("intent_router")
    graph_builder.add_conditional_edges(
        "intent_router",
        _route_after_intent,
        {
            "context_fetcher": "context_fetcher",
            "answer_composer": "answer_composer",
        },
    )
    graph_builder.add_edge("context_fetcher", "answer_composer")
    graph_builder.add_edge("answer_composer", END)

    return graph_builder.compile(checkpointer=select_state_checkpointer())


knowledge_graph = compile_cognitive_graph()
