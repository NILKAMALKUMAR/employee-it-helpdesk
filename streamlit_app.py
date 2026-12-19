"""Streamlit interface for the Employee IT Help Desk capstone."""

import os
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory

import streamlit as st
from langchain_core.messages import AIMessage, HumanMessage
from streamlit.errors import StreamlitSecretNotFoundError

from helpdesk import build_graph, live_decider

CONFIG = {"configurable": {"thread_id": "streamlit"}}


def setting(name: str, default: str = "") -> str:
    try:
        return st.secrets.get(name, os.getenv(name, default)).strip()
    except StreamlitSecretNotFoundError:
        return os.getenv(name, default).strip()


def run_turn(prompt: str) -> None:
    graph = st.session_state.graph
    trace = []
    for update in graph.stream({"messages": [HumanMessage(content=prompt)]}, CONFIG):
        for node, changes in update.items():
            calls = [
                call["name"]
                for message in changes.get("messages", [])
                if isinstance(message, AIMessage)
                for call in message.tool_calls
            ]
            trace.append(f"{node} → {', '.join(calls)}" if calls else node)

    state = graph.get_state(CONFIG).values
    st.session_state.turns.append((prompt, state["messages"][-1].content, trace))
    st.session_state.pending = bool(state.get("pending"))


st.set_page_config(page_title="Employee IT Help Desk", page_icon="🛠️")
st.title("Employee IT Help Desk")
st.caption("Search IT guidance, check ticket status, or report a new issue.")

key = setting("GROQ_API_KEY")
if not key:
    st.info("Set GROQ_API_KEY in Streamlit Secrets to enable live chat.")
    st.stop()

if "graph" not in st.session_state:
    directory = TemporaryDirectory(prefix="employee-helpdesk-")
    # Each browser session owns its graph, checkpointer, and sample ticket database.
    st.session_state.ticket_directory = directory
    decide = partial(
        live_decider, api_key=key, model_name=setting("GROQ_MODEL", "openai/gpt-oss-20b")
    )
    st.session_state.graph = build_graph(Path(directory.name) / "tickets.sqlite3", decide)
    st.session_state.turns = []
    st.session_state.pending = False

with st.sidebar:
    show_trace = st.toggle("Show workflow trace", value=True)
    st.caption("Sample data. Tickets are scoped to this browser session.")
    st.markdown("**Try it**")
    st.markdown("- Search for VPN troubleshooting.\n- What is the status of ticket #123?\n"
                "- Log a printer jam at HQ floor 2.")

for user_text, reply, trace in st.session_state.turns:
    with st.chat_message("user"):
        st.text(user_text)
    with st.chat_message("assistant"):
        st.text(reply)
        if show_trace:
            with st.expander("Workflow trace"):
                st.code("\n".join(trace), language=None)

if st.session_state.pending:
    confirm, cancel = st.columns(2)
    if confirm.button("Confirm ticket", key="confirm_ticket", type="primary"):
        run_turn("confirm")
        st.rerun()
    if cancel.button("Cancel draft", key="cancel_ticket"):
        run_turn("cancel")
        st.rerun()

prompt = st.chat_input("Describe an IT issue or ask for a ticket status")
if prompt and prompt.strip():
    with st.spinner("Checking your request…"):
        run_turn(prompt.strip())
    st.rerun()

