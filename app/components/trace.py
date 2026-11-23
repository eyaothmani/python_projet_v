"""Pipeline trace: one row per executed LangGraph node, with its result and duration."""
from html import escape


def step_summary(node: str, update: dict) -> str:
    """One short result per node, as shown in the trace."""
    if node == "detect_version":
        if update.get("unsupported"):
            return f'{", ".join(update["unsupported"])} not indexed'
        return ", ".join(update.get("versions", [])) or "given"
    if node == "refuse_version":
        return "refused"
    if node == "classify_intent":
        return update.get("intent", "given")
    if node in ("retrieve", "retrieve_both"):
        return f'{len(update.get("docs", []))} passages'
    if node == "generate_answer":
        return f'attempt {update.get("attempts", 1)}'
    if node == "check_answer":
        if update.get("feedback"):
            return "RETRY"
        return "NOT VERIFIED" if update.get("unresolved") else "PASS"
    return ""


def trace_row(step: dict) -> str:
    summary = step_summary(step["node"], step["update"])
    return f"""<div class="trace-row"><span>{escape(step["node"])}</span>
      <span class="{'bad' if summary in ('RETRY', 'NOT VERIFIED') else 'ok'}">{escape(summary)}</span>
      <span class="muted">{step["seconds"]:.1f} s</span></div>"""


def trace_panel(trace: list[dict], running: bool) -> str:
    """The trace so far; while `running`, a spinner row shows the node being executed."""
    rows = "".join(trace_row(step) for step in trace)
    if running:
        rows += '<div class="trace-row run"><span><span class="spin"></span>running…</span><span></span><span></span></div>'
    total = sum(step["seconds"] for step in trace)
    state = '<span class="accent">RUNNING</span>' if running else f'<span class="ok">DONE · {total:.1f} s</span>'
    return f"""
<div class="trace mono small"><div class="trace-head"><span>&gt;_ Pipeline trace</span>{state}</div>{rows}
  <div class="trace-foot muted">LangGraph · stream_mode="updates"</div></div>"""
