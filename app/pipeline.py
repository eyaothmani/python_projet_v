"""Connection between the interface and the assistant: load it once, run a question with a live trace."""
from pathlib import Path

import streamlit as st

from app.components.inspector import inspector_head
from app.components.trace import trace_panel
from src.config import VERSIONS
from src.graph.runner import run_with_trace
from src.graph.workflow import get_graph
from src.retrieval.vector import get_store

STYLES = Path(__file__).with_name("styles")


@st.cache_resource(show_spinner="Loading the embedding model and the LLM...")
def load_pipeline() -> str | None:
    """Load the model and the graph once per server; return an error message if the LLM is not configured."""
    get_store()
    try:
        get_graph()
    except RuntimeError as error:
        return str(error)
    return None


@st.cache_data
def index_size() -> int:
    """Number of chunks in the vector index (both versions)."""
    return len(get_store().get(include=[])["ids"])


@st.cache_data
def load_css() -> str:
    """All style sheets of app/styles, in name order."""
    return "\n".join(path.read_text(encoding="utf-8") for path in sorted(STYLES.glob("*.css")))


def run_question(question: str, mode: str, version: str, slot) -> None:
    """Run the pipeline, showing the trace live in `slot`, and keep the result for the next reruns."""
    def show(trace: list[dict]) -> None:
        slot.markdown(inspector_head() + trace_panel(trace, running=True), unsafe_allow_html=True)

    show([])
    if mode == "Compare":
        state, trace = run_with_trace(question, intent="compare", versions=VERSIONS, on_step=show)
    else:
        state, trace = run_with_trace(question, version=version, on_step=show)
    ids = [s["section_id"] for s in state["sources"]]
    cited = [s["section_id"] for s in state["sources"] if s["cited"]]
    st.session_state.update(result=state, trace=trace, selected=(cited or ids or [None])[0])
