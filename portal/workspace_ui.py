"""Primary Streamlit console for GCP Autonomous Intelligence."""

import os
import time
import uuid
import logfire
import requests
import streamlit as st
from dotenv import load_dotenv

# Resolve repository root .env when launched locally
ROOT_ENV = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".env"))
load_dotenv(dotenv_path=ROOT_ENV)


def _configure_portal_telemetry() -> str:
    token = os.getenv("LOGFIRE_WRITE_KEY") or os.getenv("LOGFIRE_TOKEN")
    if not token:
        return "Inactive (No Token)"
    try:
        logfire.configure(service_name="autointel-portal-ui", token=token)
        return "Active"
    except Exception as exc:
        return f"Degraded ({exc})"


TELEMETRY_STATE = _configure_portal_telemetry()

st.set_page_config(
    page_title="GCP Autonomous Intelligence",
    page_icon="🧠",
    layout="wide",
)

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = str(uuid.uuid4())
    logfire.info(f"Started portal session {st.session_state.conversation_id}")

if "transcript" not in st.session_state:
    st.session_state.transcript = []

with st.sidebar:
    st.header("Autonomous Control Panel")
    st.caption("GCP Autonomous Intelligence Platform")
    st.divider()
    st.metric("Session ID", st.session_state.conversation_id[:8])
    st.info(f"Observability: {TELEMETRY_STATE}")

    if st.button("Reset Conversation", use_container_width=True, type="primary"):
        logfire.info(f"Resetting conversation {st.session_state.conversation_id}")
        st.session_state.transcript = []
        st.session_state.conversation_id = str(uuid.uuid4())
        st.rerun()

st.title("GCP Autonomous Intelligence")
st.caption("Ask architecture, Kubernetes, or infrastructure questions grounded in your indexed corpus.")

for turn in st.session_state.transcript:
    with st.chat_message(turn["role"]):
        st.markdown(turn["content"])

if user_prompt := st.chat_input("Enter a technical or follow-up question..."):
    with logfire.span(
        "Portal: User Inquiry",
        conversation_id=st.session_state.conversation_id,
    ):
        st.session_state.transcript.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.markdown(user_prompt)

        with st.chat_message("assistant"):
            gateway_url = os.getenv("GATEWAY_BASE_URL", "http://localhost:8000").rstrip("/")
            endpoint = f"{gateway_url}/v1/ask"

            with st.status("Orchestrating cognitive pipeline...", expanded=True) as status_box:
                try:
                    response = requests.post(
                        endpoint,
                        json={
                            "prompt": user_prompt,
                            "conversation_id": st.session_state.conversation_id,
                        },
                        timeout=60,
                    )
                    response.raise_for_status()
                    payload = response.json()

                    for step_note in payload.get("trace_steps", []):
                        st.write(f"- {step_note}")

                    latency = payload.get("latency_ms")
                    label = (
                        f"Pipeline completed ({latency:.0f} ms)"
                        if isinstance(latency, (int, float))
                        else "Pipeline completed"
                    )
                    status_box.update(label=label, state="complete", expanded=False)

                    excerpts = payload.get("evidence_excerpts", [])
                    if excerpts:
                        with st.expander(f"Grounded Evidence ({len(excerpts)} excerpts)"):
                            for idx, snippet in enumerate(excerpts, start=1):
                                summary = snippet[:96].replace("\n", " ") + "..."
                                with st.expander(f"Excerpt {idx}: {summary}"):
                                    st.markdown(snippet)
                except Exception as exc:
                    logfire.error(f"Gateway invocation error: {exc}")
                    status_box.update(label="Gateway unreachable", state="error")
                    st.error(f"Unable to reach gateway at {gateway_url}: {exc}")
                    st.stop()

            answer_text = payload.get("reply", "No response returned.")
            stream_slot = st.empty()
            rendered = ""
            for token in answer_text.split(" "):
                rendered += token + " "
                stream_slot.markdown(rendered + "▌")
                time.sleep(0.015)
            stream_slot.markdown(answer_text)

            st.session_state.transcript.append({"role": "assistant", "content": answer_text})
