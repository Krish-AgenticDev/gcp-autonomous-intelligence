"""FastAPI application entrypoint for GCP Autonomous Intelligence."""

import time
import uuid
from fastapi import FastAPI, Response

from autointel.core.telemetry import TelemetryBootstrap

# Activate distributed tracing before importing orchestration/persistence modules
TelemetryBootstrap.activate(service_name="autointel-api-gateway")

import logfire
from autointel.api.schemas import InquiryRequest, InquiryResponse
from autointel.orchestration.workflow import knowledge_graph
from autointel.persistence.audit_repository import get_audit_repository
from autointel.persistence.semantic_cache import get_response_cache


def create_gateway_app() -> FastAPI:
    """Build and configure the FastAPI application instance."""
    application = FastAPI(
        title="GCP Autonomous Intelligence Gateway",
        version="2.0.0",
        description="Autonomous cognitive retrieval, semantic reranking, and synthesis API on GCP.",
    )

    @application.get("/health")
    def health_check():
        return {"service": "autointel-api-gateway", "state": "operational"}

    @application.get("/topology")
    def render_workflow_topology():
        """Export the compiled LangGraph topology as a PNG diagram."""
        try:
            diagram_bytes = knowledge_graph.get_graph().draw_mermaid_png()
            return Response(content=diagram_bytes, media_type="image/png")
        except Exception as exc:
            return {"error": f"Topology rendering unavailable: {exc}"}

    @application.post("/v1/ask", response_model=InquiryResponse)
    def handle_inquiry(payload: InquiryRequest):
        """Process a user inquiry through semantic cache, cognitive graph, and audit log."""
        started = time.perf_counter()
        cache = get_response_cache()
        audit_repo = get_audit_repository()

        try:
            cached_reply = cache.lookup(payload.prompt)
            if cached_reply:
                elapsed_ms = (time.perf_counter() - started) * 1000
                return InquiryResponse(
                    prompt=payload.prompt,
                    reply=cached_reply,
                    trace_steps=["Semantic Cache Hit (Redis)"],
                    execution_status="cache_hit",
                    evidence_excerpts=[],
                    latency_ms=round(elapsed_ms, 2),
                )

            initial_context = {
                "dialogue_history": [{"role": "user", "content": payload.prompt}],
                "refined_intent": "",
                "retrieved_passages": [],
                "execution_trace": ["Initialized"],
                "phase_label": "Starting workflow",
                "synthesized_reply": "",
            }
            graph_config = {"configurable": {"thread_id": payload.conversation_id}}

            outcome = knowledge_graph.invoke(initial_context, config=graph_config)
            reply_text = outcome.get("synthesized_reply") or ""
            elapsed_ms = (time.perf_counter() - started) * 1000

            if reply_text:
                cache.store_entry(payload.prompt, reply_text)

            audit_repo.record_interaction(
                trace_id=str(uuid.uuid4()),
                user_prompt=payload.prompt,
                assistant_reply=reply_text,
                duration_seconds=elapsed_ms / 1000.0,
                extra_attributes={"conversation_id": payload.conversation_id},
            )

            return InquiryResponse(
                prompt=payload.prompt,
                reply=reply_text,
                trace_steps=outcome.get("execution_trace", []),
                execution_status=outcome.get("phase_label", "completed"),
                evidence_excerpts=outcome.get("retrieved_passages", []),
                latency_ms=round(elapsed_ms, 2),
            )
        except Exception as exc:
            logfire.error(f"Gateway execution error: {exc}")
            elapsed_ms = (time.perf_counter() - started) * 1000
            return InquiryResponse(
                prompt=payload.prompt,
                reply="An internal error occurred while synthesizing your request. Please retry shortly.",
                trace_steps=["Execution interrupted by internal exception"],
                execution_status="error",
                evidence_excerpts=[],
                latency_ms=round(elapsed_ms, 2),
            )

    return application


gateway_app = create_gateway_app()
