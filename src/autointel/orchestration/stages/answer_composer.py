"""Stage 3: Grounded technical synthesis and conversational response composition."""

import logfire
from langchain_groq import ChatGroq

from autointel.core.settings import get_platform_config
from autointel.orchestration.context import WorkflowContext
from autointel.orchestration.stages.intent_router import DIRECT_DIALOGUE_TOKEN

MAX_CONTEXT_BUDGET_CHARS = 24000


def _build_composer_llm() -> ChatGroq:
    cfg = get_platform_config()
    return ChatGroq(
        api_key=cfg.groq_api_key,
        model=cfg.groq_model_id,
        temperature=0.1,
    )


def compose_grounded_answer(context: WorkflowContext) -> dict:
    """Generate the final assistant reply from dialogue memory or reranked documentation."""
    intent_token = context["refined_intent"]
    history_lines = []
    for turn in context["dialogue_history"][:-1]:
        speaker = "User" if turn["role"] == "user" else "Assistant"
        history_lines.append(f"{speaker}: {turn['content']}")
    transcript = "\n".join(history_lines)

    latest_utterance = (
        context["dialogue_history"][-1]["content"] if context["dialogue_history"] else ""
    )

    if intent_token == DIRECT_DIALOGUE_TOKEN:
        logfire.info("Composing direct conversational reply")
        synthesis_prompt = (
            "You are an autonomous enterprise engineering assistant on GCP.\n"
            "Respond concisely using the prior dialogue transcript.\n\n"
            f"DIALOGUE TRANSCRIPT:\n{transcript or '(none)'}\n\n"
            f'USER UTTERANCE:\n"{latest_utterance}"'
        )
    else:
        logfire.info("Composing evidence-grounded technical reply")
        assembled_chunks = []
        running_chars = 0
        for excerpt in context["retrieved_passages"]:
            if running_chars + len(excerpt) > MAX_CONTEXT_BUDGET_CHARS:
                logfire.warning("Truncated remaining excerpts to respect token ceiling")
                break
            assembled_chunks.append(excerpt)
            running_chars += len(excerpt)

        evidence_block = "\n\n".join(assembled_chunks)
        synthesis_prompt = (
            "You are a Principal Cloud Systems Architect.\n"
            "Provide an accurate, structured answer grounded strictly in the VERIFIED EVIDENCE below.\n\n"
            f"VERIFIED EVIDENCE:\n{evidence_block or '(no matching evidence retrieved)'}\n\n"
            f"DIALOGUE TRANSCRIPT:\n{transcript or '(none)'}\n\n"
            f'ENGINEER QUESTION:\n"{latest_utterance}"'
        )

    llm = _build_composer_llm()
    with logfire.span("Stage: Answer Composer"):
        try:
            completion = llm.invoke(synthesis_prompt)
            reply_text = completion.content
            logfire.info("Assistant reply synthesized successfully")
            return {
                "synthesized_reply": reply_text,
                "phase_label": "Completed",
                "dialogue_history": [{"role": "assistant", "content": reply_text}],
            }
        except Exception as exc:
            logfire.error(f"Reply synthesis failed: {exc}")
            raise
