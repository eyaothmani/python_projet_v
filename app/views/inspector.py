"""Right column: the selected source, the checks of check_answer and the pipeline trace."""
import streamlit as st

from app.components.checks import check_panel
from app.components.inspector import inspector_empty, inspector_head, inspector_source
from app.components.trace import trace_panel


def show_inspector(state: dict | None, trace: list[dict]) -> None:
    st.markdown(inspector_head(), unsafe_allow_html=True)
    if not state:
        st.markdown(inspector_empty(), unsafe_allow_html=True)
        return
    docs = {d.metadata["section_id"]: d for d in state.get("docs", [])}
    source = next((s for s in state["sources"] if s["section_id"] == st.session_state.get("selected")), None)
    if source:
        doc = docs.get(source["section_id"])
        text, score = (doc.page_content, doc.metadata.get("score")) if doc else ("", None)
        st.markdown(inspector_source(source, text, score), unsafe_allow_html=True)
    st.markdown(check_panel(state) + trace_panel(trace, running=False), unsafe_allow_html=True)
    if source:
        st.link_button("Open documentation ↗", source["url"], use_container_width=True)
