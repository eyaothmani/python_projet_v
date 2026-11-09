"""Rendering for answer validation status."""
from html import escape


def check_panel(state: dict) -> str:
    """Summarize answer check results and citation coverage."""
    sources = state.get("sources", [])
    cited_count = sum(bool(source.get("cited")) for source in sources)
    attempts = state.get("attempts", 1)
    status = "Corrected once" if attempts > 1 else "Checked"
    answer = escape(str(state.get("answer", "")))
    return (
        f'<section class="check-panel"><strong>{status}</strong>'
        f'<span>{cited_count} cited</span><p>{answer}</p></section>'
    )
