# Orchestration and Reranking

The autonomous orchestration layer uses a deterministic three-stage LangGraph state machine (`src/autointel/orchestration/workflow.py`) operating over the `WorkflowContext` schema.

## Workflow Stages

### 1. Intent Router (`intent_router.py`)
- Evaluates the full `dialogue_history` alongside the latest user turn using Groq (`llama-3.3-70b-versatile`, `temperature=0.0`).
- Emits `DIRECT_DIALOGUE` for greetings, acknowledgments, or questions answerable strictly from prior turns.
- Otherwise emits a refined technical search phrase and routes execution to `context_fetcher`.

### 2. Context Fetcher (`context_fetcher.py`)
Executes two-stage retrieval to filter out distractor documents:
1. **Bi-Encoder Recall (`QdrantIndexGateway`)**: Encodes the refined query via Vertex AI `text-embedding-004` and retrieves the top 15 candidates using Cosine similarity.
2. **Cross-Encoder Precision (`OnnxCrossEncoderReranker`)**: Passes the 15 candidate passages jointly with the query through FlashRank (`ms-marco-MiniLM-L-6-v2` quantized ONNX) on CPU, retaining the top 5 excerpts. If local ONNX initialization fails, the stage degrades gracefully to the dense Qdrant ranking.

### 3. Answer Composer (`answer_composer.py`)
- Synthesizes either a memory-backed conversational reply or an evidence-grounded technical response (`temperature=0.1`).
- Enforces a `24,000`-character evidence budget (`MAX_CONTEXT_BUDGET_CHARS`) to remain safely within Groq token-per-minute limits.
