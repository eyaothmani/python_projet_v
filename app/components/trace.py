"""Rendering for graph execution traces."""
from html import escape


def trace_panel(trace: list[dict], running: bool = False) -> str:
    """Render graph steps and their final/retry status."""
    if running:
        return '<section class="trace-panel">running</section>'

    items = []
    for step in trace:
        node = escape(str(step.get("node", "")))
        update = step.get("update") or {}
        if node == "check_answer":
            status = "RETRY" if update.get("feedback") else "DONE"
        else:
            values = update.get("versions", [])
            status = ", ".join(escape(str(value)) for value in values) if values else node
        seconds = step.get("seconds", 0)
        items.append(f"<li><strong>{node}</strong>: {status} <small>{seconds}s</small></li>")
    return f'<section class="trace-panel"><ol>{"".join(items)}</ol><small>DONE</small></section>'
