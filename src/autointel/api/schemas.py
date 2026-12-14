"""Pydantic request and response contracts for the GCP Autonomous Intelligence gateway."""

from typing import List, Optional
from pydantic import BaseModel, Field


class InquiryRequest(BaseModel):
    """Payload accepted by the cognitive synthesis endpoint."""

    prompt: str = Field(..., min_length=1, description="End-user question or message")
    conversation_id: str = Field(
        default="anonymous-session",
        description="Thread identifier for multi-turn state persistence",
    )


class InquiryResponse(BaseModel):
    """Structured response returned to client portals."""

    prompt: str
    reply: str
    trace_steps: List[str] = Field(default_factory=list)
    execution_status: str
    evidence_excerpts: List[str] = Field(default_factory=list)
    latency_ms: Optional[float] = None
