"""Shared state contract propagated across cognitive workflow stages."""

import operator
from typing import Annotated, Dict, List, TypedDict


class WorkflowContext(TypedDict):
    """Typed state container for the Autonomous Intelligence LangGraph engine."""

    dialogue_history: Annotated[List[Dict[str, str]], operator.add]
    refined_intent: str
    retrieved_passages: List[str]
    execution_trace: List[str]
    phase_label: str
    synthesized_reply: str
