"""Web interface: question, version selector, cited answer, source map, inspector and live pipeline trace.

Run from the project root: python -m streamlit run app/streamlit_app.py
The trace on the right is filled node by node while LangGraph runs (stream_mode="updates").
"""
import os

import streamlit as st

from app.components.frame import footer, topbar
from app.errors import failure_message
from app.pipeline import index_size, load_css, load_pipeline, run_question
from app.views.inspector import show_inspector
from app.views.query import show_query
from app.views.results import show_results


def main() -> None:
    st.set_page_config(page_title="VersionDocs · Python 3.11 / 3.12", page_icon="🐍", layout="wide")
    st.markdown(f"<style>{load_css()}</style>", unsafe_allow_html=True)
    llm_error = load_pipeline()
    st.markdown(topbar(index_size()), unsafe_allow_html=True)
    if llm_error:
        st.error(f"LLM not configured: {llm_error}")
        st.stop()

    left, right = st.columns([0.66, 0.34], gap="medium")
    with right:
        inspector = st.container(key="inspector")
    with left, st.container(key="main_panel"):
        submitted, question, mode, version = show_query()

    if submitted and question.strip():
        with inspector:
            slot = st.empty()
            try:
                run_question(question, mode, version, slot)
            except Exception as error:  # API quota, network problem or question refused: say so, do not crash
                st.error(failure_message(error))
            slot.empty()

    result, trace = st.session_state.get("result"), st.session_state.get("trace", [])
    if result:
        with left, st.container(key="results"):
            show_results(result, trace)
    with inspector:
        show_inspector(result, trace)
    st.markdown(footer(index_size(), os.getenv("LLM_MODEL", "not configured")), unsafe_allow_html=True)


main()
