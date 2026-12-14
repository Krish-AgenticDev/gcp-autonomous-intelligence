"""Streamlit Community Cloud deployment console connecting to a remote Cloud Run gateway."""

import os
import time
import uuid
import logfire
import requests
import streamlit as st


def _init_cloud_telemetry() -> str:
    try:
        token = st.secrets.get("LOGFIRE_WRITE_KEY") or os.getenv("LOGFIRE_WRITE_KEY")
        if not token:
            return "Standby (No Token)"
        logfire.configure(service_name="autointel-cloud-portal", token=token)
        return "Active"
    except Exception:
        return "Standby"


TELEMETRY_STATE = _init_cloud_telemetry()

st.set_page_config(
    page_title="GCP Autonomous Intelligence Portal",
    page_icon="🧠",
    layout="wide",
)

if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = str(uuid.uuid4())

if "transcript" not in st.session_state:
    st.session_state.transcript = []

default_gateway = ""
try:
    default_gateway = st.secrets.get("GATEWAY_BASE_URL", "")
except Exception:
    default_gateway = os.getenv("GATEWAY_BASE_URL", "http://localhost:8000")

with st.sidebar:
    st.header("Autonomous Intelligence Console")
    gateway_input = st.text_input(
        "Gateway Service URL",
        value=default_gateway or "http://localhost:8000",
        help="Cloud Run HTTPS URL for the GCP Autonomous Intelligence Gateway",
    )
    st.divider()
    st.info(f"Observability: {TELEMETRY_STATE}")
    st.metric("Session ID", st.session_state.conversation_id[:8])

    if st.button("Clear Session", use_container_width=True, type="primary"):
        st.session_state.transcript = []
        st.session_state.conversation_id = str(uuid.uuid4())
        st.rerun()

st.title("GCP Autonomous Intelligence")

for turn in st.session_state.transcript:
    with st.chat_message(turn["role"]):
        st.markdown(turn["content"])

if user_prompt := st.chat_input("Ask about indexed engineering documentation..."):
    st.session_state.transcript.append({"role": "user", "content": user_prompt})
    with st.chat_message("user"):
        st.markdown(user_prompt)

    with st.chat_message("assistant"):
        endpoint = f"{gateway_input.rstrip('/')}/v1/ask"
        with st.status("Querying remote cognitive engine...", expanded=True) as status_box:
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

                status_box.update(label="Response synthesized", state="complete", expanded=False)

                excerpts = payload.get("evidence_excerpts", [])
                if excerpts:
                    with st.expander(f"Evidence Excerpts ({len(excerpts)})"):
                        for idx, snippet in enumerate(excerpts, start=1):
                            st.markdown(f"**Excerpt {idx}**\n\n{snippet}")
            except Exception as exc:
                status_box.update(label="Remote gateway error", state="error")
                st.error(f"Request to {endpoint} failed: {exc}")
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
