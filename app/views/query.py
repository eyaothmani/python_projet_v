"""Top of the left column: page header, mode switch and the question form."""
import streamlit as st

from app.components.frame import page_header, query_hints, query_label
from src.config import MAX_QUESTION_CHARS, VERSIONS

PLACEHOLDER = {"Ask": "e.g. How do I split an iterable into batches?", "Compare": "e.g. f-strings"}


def show_query() -> tuple[bool, str, str, str]:
    """Return (submitted, question, mode, version)."""
    st.markdown(page_header(), unsafe_allow_html=True)
    mode = st.segmented_control("Mode", ["Ask", "Compare"], default="Ask", key="mode", label_visibility="collapsed") or "Ask"
    st.markdown(query_label(mode), unsafe_allow_html=True)
    with st.form("query", border=True):
        question_col, version_col, button_col = st.columns([0.64, 0.18, 0.18], vertical_alignment="bottom")
        question = question_col.text_input("Question", placeholder=PLACEHOLDER[mode], max_chars=MAX_QUESTION_CHARS,
                                          label_visibility="collapsed")
        version = version_col.selectbox("Version", ["auto"] + VERSIONS, label_visibility="collapsed",
                                        disabled=mode == "Compare", help="auto: version written in the question, else the latest")
        submitted = button_col.form_submit_button("Search →", use_container_width=True)
    st.markdown(query_hints(), unsafe_allow_html=True)
    return submitted, question, mode, version
