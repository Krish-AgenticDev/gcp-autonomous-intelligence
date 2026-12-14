# Architecture Overview

GCP Autonomous Intelligence separates query serving, autonomous ingestion, and user presentation into three stateless Cloud Run microservices backed by managed GCP data stores and Qdrant Cloud.

## Service Boundaries

1. **Autonomous Intelligence Gateway (`src/autointel/api/server.py`)**
   - Exposes `GET /health`, `GET /topology`, and `POST /v1/ask`.
   - Enforces a cache-first lookup against `VectorResponseCache` before invoking the compiled LangGraph workflow.
   - Persists execution duration and trace attributes into Cloud SQL via `PostgresAuditRepository`.

2. **Autonomous Ingestion Worker (`src/autointel/pipelines/ingest_worker.py`)**
   - Deployed with internal-only ingress on Cloud Run.
   - Triggered automatically by Eventarc whenever an object is finalized in the GCS landing bucket.
   - Supports CLI batch mode for local or CI-driven corpus indexing.

3. **Operator Portal (`portal/workspace_ui.py` & `portal/cloud_portal.py`)**
   - Provides a conversational Streamlit UI displaying intermediate trace steps, latency measurements, and expandable evidence excerpts returned by `/v1/ask`.

## End-to-End Sequence

```mermaid
sequenceDiagram
    autonumber
    actor Operator
    participant Portal as Streamlit Portal
    participant Gateway as FastAPI Gateway
    participant Cache as Redis Semantic Cache
    participant Graph as LangGraph Engine
    participant Qdrant as Qdrant + FlashRank
    participant PG as Cloud SQL Postgres

    Operator->>Portal: Submits prompt
    Portal->>Gateway: POST /v1/ask (prompt, conversation_id)
    Gateway->>Cache: lookup(prompt)
    alt Cache Hit
        Cache-->>Gateway: Cached answer
        Gateway-->>Portal: 200 OK (execution_status=cache_hit)
    else Cache Miss
        Gateway->>Graph: invoke(WorkflowContext, thread_id)
        Graph->>Graph: intent_router stage
        opt Technical Inquiry
            Graph->>Qdrant: Top-15 cosine search + Top-5 ONNX rerank
            Qdrant-->>Graph: Prioritized excerpts
        end
        Graph->>Graph: answer_composer stage
        Graph->>PG: Save checkpoint state
        Graph-->>Gateway: Synthesized reply & trace
        Gateway->>Cache: store_entry(prompt, reply)
        Gateway->>PG: record_interaction(...)
        Gateway-->>Portal: 200 OK (reply, evidence_excerpts)
    end
```
