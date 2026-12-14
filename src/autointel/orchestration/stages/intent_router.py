"""Stage 1: Conversation-aware intent classification and query refinement."""

import logfire
from langchain_groq import ChatGroq

from autointel.core.settings import get_platform_config
from autointel.orchestration.context import WorkflowContext

DIRECT_DIALOGUE_TOKEN = "DIRECT_DIALOGUE"


def _build_router_llm() -> ChatGroq:
    cfg = get_platform_config()
    return ChatGroq(
        api_key=cfg.groq_api_key,
        model=cfg.groq_model_id,
        temperature=0.0,
    )


def evaluate_intent(context: WorkflowContext) -> dict:
    """Classify whether the incoming turn needs retrieval or can be answered from dialogue memory."""
    history_lines = []
    for turn in context["dialogue_history"][:-1]:
        speaker = "User" if turn["role"] == "user" else "Assistant"
        history_lines.append(f"{speaker}: {turn['content']}")
    transcript = "\n".join(history_lines)

    latest_utterance = (
        context["dialogue_history"][-1]["content"] if context["dialogue_history"] else ""
    )

    routing_prompt = (
        "You are the Autonomous Query Routing Coordinator for GCP Autonomous Intelligence.\n"
        "Inspect the dialogue history and the newest user utterance.\n\n"
        f"DIALOGUE TRANSCRIPT:\n{transcript or '(empty)'}\n\n"
        f'NEWEST UTTERANCE:\n"{latest_utterance}"\n\n'
        "Decision rules:\n"
        f"1. Output '{DIRECT_DIALOGUE_TOKEN}' if the utterance is casual conversation (greetings, thanks) "
        "or can be resolved strictly from the dialogue transcript above.\n"
        "2. Otherwise, rewrite the request into a focused technical search phrase targeting "
        "cloud infrastructure, Kubernetes workloads, hardware architecture, or networking documentation.\n\n"
        f"Return ONLY '{DIRECT_DIALOGUE_TOKEN}' or the refined search phrase."
    )

    llm = _build_router_llm()
    with logfire.span("Stage: Intent Router"):
        verdict = llm.invoke(routing_prompt).content.strip()
        logfire.info(f"Routing verdict resolved: {verdict}")

    if verdict == DIRECT_DIALOGUE_TOKEN:
        return {
            "refined_intent": DIRECT_DIALOGUE_TOKEN,
            "phase_label": "Resolving via conversation memory",
            "execution_trace": ["Route: Direct Dialogue", "Vector Lookup: Bypassed"],
        }

    return {
        "refined_intent": verdict,
        "phase_label": f"Executing knowledge lookup for: {verdict}",
        "execution_trace": ["Route: Knowledge Retrieval", f"Refined Query: {verdict}"],
    }
