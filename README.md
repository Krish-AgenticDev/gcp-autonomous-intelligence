# GCP Autonomous Cognitive Knowledge Intelligence

**GCP Autonomous Cognitive Knowledge Intelligence** (`gcp-autonomous-intelligence`) is an enterprise-grade, event-driven **Autonomous Intelligence** platform engineered on **Google Cloud Platform (GCP)**. Designed for high-signal knowledge synthesis at scale, it unifies a self-directing **LangGraph** cognitive engine, two-stage semantic retrieval and local ONNX cross-encoder reranking, zero-touch Eventarc ingestion, distributed Redis semantic caching, and durable Cloud SQL state persistence.

---

## Autonomous Intelligence Pillars

- **Self-Directing Cognitive Orchestration**: An adaptive **LangGraph** state machine (`autointel.orchestration`) inspects conversation context and autonomously decides whether an inquiry can be resolved directly from thread memory or requires multi-stage knowledge synthesis.
- **Zero-Noise Grounded Retrieval**: Separates authoritative engineering knowledge from distractor noise using a two-stage pipeline: high-recall dense vector search (**Vertex AI `text-embedding-004` + Qdrant Cloud**) followed by precision **ONNX Cross-Encoder Reranking** (**FlashRank**).
- **Autonomous Event-Driven Ingestion**: Watches a Cloud Storage landing zone via **Google Cloud Eventarc** (`autointel.pipelines.ingest_worker`). Newly finalized PDFs (with automated 15-page synchronous windowing for **Google Cloud Document AI**), HTML, plain text, and Office Open XML files are parsed, paragraph-segmented, vectorized, and indexed without manual intervention.
- **Low-Latency Semantic Memory & Caching**: Accelerates repeated or semantically equivalent queries via **Memorystore for Redis** (`VectorResponseCache`), while persisting multi-turn conversation checkpoints and interaction audits in **Cloud SQL for PostgreSQL**, with seamless standalone in-memory fallback for local execution.
- **End-to-End Distributed Observability**: Traces every gateway span, routing decision, cross-encoder latency metric, and ingestion job through **Pydantic Logfire** (OpenTelemetry) and **LangSmith**.

---

## Autonomous Execution Architecture

```mermaid
flowchart LR
    Operator(["Operator / Client"]) --> Portal["Streamlit Intelligence Console"]
    Portal -->|"POST /v1/ask"| Gateway["FastAPI Autonomous Gateway"]
    Gateway --> Cache{"Redis Semantic Cache"}
    Cache -->|"Semantic Hit"| Portal
    Cache -->|"Cache Miss"| Router["Autonomous Intent Router"]
    Router -->|"Memory-Sufficient"| Composer["Grounded Answer Composer"]
    Router -->|"Knowledge-Required"| Fetcher["Two-Stage Context Fetcher"]
    Fetcher --> Qdrant[("Qdrant Vector Index")]
    Qdrant --> Reranker["ONNX Cross-Encoder"]
    Reranker --> Composer
    Composer --> Postgres[("Cloud SQL Checkpoints & Audits")]
    Composer --> Portal
```

---

## Repository Architecture

```text
gcp-autonomous-intelligence/
├── src/autointel/
│   ├── core/                # Immutable PlatformConfig and Logfire telemetry bootstrap
│   ├── orchestration/       # LangGraph WorkflowContext, hybrid checkpointer, and 3 cognitive stages
│   ├── knowledge/           # Vertex AI dense embedder, Qdrant gateway, ONNX cross-encoder
│   ├── persistence/         # Cloud SQL audit repository and Redis semantic vector cache
│   ├── pipelines/           # Eventarc worker, paragraph segmenter, and format extractors
│   └── api/                 # FastAPI gateway (/health, /topology, /v1/ask)
├── portal/                  # Streamlit local & cloud autonomous intelligence consoles
├── containers/              # Production microservice Dockerfiles (api, ingest, portal)
├── ci/                      # Google Cloud Build CI/CD pipeline
├── infra/                   # Modular Terraform IaC for end-to-end GCP provisioning
├── docs/                    # Architecture, ingestion, orchestration, and operations manuals
└── datasets/                # Verified vs. distractor corpus structure
```

---

## Enterprise Technology Stack

| Capability Domain | Platform & Libraries |
| :--- | :--- |
| **Autonomous Orchestration** | LangGraph, LangChain, Groq (`llama-3.3-70b-versatile`) |
| **API & Microservices** | Python 3.11, FastAPI, Uvicorn, Pydantic v2 |
| **Embeddings & Vector Index** | Google Vertex AI (`text-embedding-004`, 768-d), Qdrant Cloud |
| **Precision Reranking** | FlashRank (`ms-marco-MiniLM-L-6-v2` quantized ONNX) |
| **Memory & Semantic Cache** | Cloud SQL PostgreSQL 15 (`psycopg_pool`, `pg8000`), Memorystore Redis (`redisvl`) |
| **Autonomous Ingestion & OCR** | Google Cloud Eventarc, Document AI, Cloud Storage, BeautifulSoup4, `unstructured`, `pypdf` |
| **Cloud Infrastructure & CI** | Terraform >= 1.6, Cloud Run v2, VPC Networking, Artifact Registry, Cloud Build |
| **Observability & Auditing** | Pydantic Logfire (OpenTelemetry), LangSmith, PostgreSQL Audit Repository |

---

## Technical Documentation

1. [Architecture Overview](docs/01-architecture-overview.md): Microservice boundaries and runtime sequence
2. [Ingestion and OCR Pipeline](docs/02-ingestion-and-ocr-pipeline.md): Eventarc automation, Document AI windowing, and segmentation
3. [Orchestration and Reranking](docs/03-orchestration-and-reranking.md): Autonomous routing and bi-encoder/cross-encoder retrieval
4. [Caching, Memory, and Observability](docs/04-caching-memory-and-observability.md): Hybrid PostgreSQL checkpoints, Redis cache, and telemetry
5. [Terraform Cloud Provisioning](docs/05-terraform-cloud-provisioning.md): Declarative GCP infrastructure modules
6. [Operations and Deployment](docs/06-operations-and-deployment.md): Cloud Build pipelines and environment reference

---

## Quickstart

```bash
# 1. Provision a Python 3.11 environment and install dependencies
python -m venv .venv
pip install -r requirements-prod.txt

# 2. Configure runtime credentials
cp .env.example .env

# 3. Run autonomous batch indexing over the sample corpus
PYTHONPATH=src python -m autointel.pipelines.ingest_worker datasets --recreate

# 4. Launch the Autonomous Gateway and Operator Console
PYTHONPATH=src uvicorn autointel.api.server:gateway_app --host 0.0.0.0 --port 8000
streamlit run portal/workspace_ui.py
```

---

*Engineered for Autonomous Enterprise Intelligence on Google Cloud Platform.*
