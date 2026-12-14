# Caching, Memory, and Observability

## Hybrid Conversation Checkpointing

`select_state_checkpointer()` in `src/autointel/orchestration/workflow.py` chooses between two backends:
- **Cloud Mode (`STANDALONE_MODE=false`)**: Uses `psycopg_pool.ConnectionPool` connected via `/cloudsql/<PG_INSTANCE_CONNECTION>` with `langgraph-checkpoint-postgres` (`PostgresSaver`) so multi-turn threads survive container restarts and horizontal scaling.
- **Standalone Mode (`STANDALONE_MODE=true`)**: Uses LangGraph `MemorySaver` in process memory for zero-dependency local runs.

## Semantic Response Cache

`VectorResponseCache` (`src/autointel/persistence/semantic_cache.py`) connects to Redis via `redisvl.extensions.llmcache.SemanticCache`:
- Embeds incoming prompts using Vertex AI `text-embedding-004` (768 dimensions).
- Serves cached responses directly when vector distance falls within `SIMILARITY_THRESHOLD = 0.15`.
- Automatically disables itself without failing requests if Redis Vector Search modules are unavailable or `STANDALONE_MODE=true`.

## Interaction Audit Repository

`PostgresAuditRepository` (`src/autointel/persistence/audit_repository.py`) records every completed `/v1/ask` invocation into the `autointel_interaction_audits` table via `cloud-sql-python-connector` and SQLAlchemy.

## Distributed Telemetry

- **Pydantic Logfire**: Configured once at process startup via `TelemetryBootstrap.activate(...)` before importing downstream modules so spans cover HTTP handling, cache checks, graph stages, Document AI windows, and Qdrant upserts.
- **LangSmith**: Enabled by `get_platform_config()` exporting `LANGCHAIN_TRACING_V2`, `LANGCHAIN_API_KEY`, and `LANGCHAIN_PROJECT`.
