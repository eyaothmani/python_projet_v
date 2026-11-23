"""Left column after a question: the cited answer and the source map with Inspect buttons."""
import streamlit as st

from app.components import answer as ui
from app.components.common import group_sources


def show_sources_column(name: str, sources: list[dict], first_position: int) -> None:
    """Header, cards and Inspect buttons of one documentation type."""
    st.markdown(ui.column_header(name, len(sources)), unsafe_allow_html=True)
    if not sources:
        st.markdown(ui.empty_column(), unsafe_allow_html=True)
    for offset, source in enumerate(sources):
        position = first_position + offset
        selected = source["section_id"] == st.session_state.get("selected")
        st.markdown(ui.source_card(source, selected, delay=0.06 * position), unsafe_allow_html=True)
        st.button("Inspect →", key=f"inspect_{position}",
                  on_click=st.session_state.update, kwargs={"selected": source["section_id"]})


def show_results(state: dict, trace: list[dict]) -> None:
    st.markdown(ui.answer_header(state), unsafe_allow_html=True)
    if state.get("notice"):  # the question names a version that was not searched
        st.warning(state["notice"])
    with st.container(key="answer_box"):
        st.markdown(state["answer"])
    st.markdown(ui.map_header(state), unsafe_allow_html=True)
    groups = group_sources(state["sources"])
    position = 0
    for column, (name, sources) in zip(st.columns(len(groups), gap="small"), groups.items()):
        with column:
            show_sources_column(name, sources, position)
        position += len(sources)
    st.markdown(ui.legend(sum(step["seconds"] for step in trace)), unsafe_allow_html=True)
