"""Answer header and source map: column headers, source cards and legend."""
from html import escape

from app.components.common import doc_type, page_name, version_chip


def answer_header(state: dict) -> str:
    versions = "".join(version_chip(v) for v in state["versions"])
    if state.get("unresolved"):
        corrected = '<span class="chip warn mono">not verified by check_answer</span>'
    elif state.get("attempts", 1) > 1:
        corrected = '<span class="chip warn mono">corrected once by check_answer</span>'
    else:
        corrected = ""
    return f"""
<div class="section-row"><span class="label mono">ANSWER</span>
  <span class="chips">{versions}<span class="chip mono">intent: {escape(state.get("intent", "-"))}</span>{corrected}</span></div>"""


def map_header(state: dict) -> str:
    sources = state.get("sources", [])
    cited = sum(s["cited"] for s in sources)
    return f"""
<div class="map-title">Source map</div>
<div class="muted small">{len(sources)} sections retrieved · {cited} cited in the answer · searched in {" and ".join(state["versions"]) or "no version"}</div>
<div class="query-row"><span class="q mono">Q</span><span class="qtext">{escape(state["question"])}</span>
  <span class="ok small">&#10003; one version per search</span></div>"""


def column_header(name: str, count: int) -> str:
    return f'<div class="col-head mono small"><span>&#128193; {escape(name)}</span><span class="muted">{count:02d}</span></div>'


def empty_column() -> str:
    return '<div class="empty small muted">No passage of this type<br>was retrieved for this question.</div>'


def source_card(source: dict, selected: bool, delay: float) -> str:
    """One retrieved section; `delay` staggers the fade-in animation of the cards."""
    status = ('<div class="foot cited">&#10003; Cited in the answer</div>' if source["cited"]
              else '<div class="foot retrieved">&#9675; Retrieved only</div>')
    titles = source["section"].split(" > ")
    path = " › ".join(titles[:-1]) or doc_type(source["section_id"])
    badge = '<span class="chip sel mono">INSPECTING</span>' if selected else version_chip(source["version"])
    return f"""
<div class="card {'selected' if selected else ''}" style="--d:{delay:.2f}s">
  <div class="card-top"><span class="mono small muted">{escape(page_name(source["section_id"]))}</span>{badge}</div>
  <div class="card-title">{escape(titles[-1])}</div>
  <div class="card-path small muted">{escape(path)}</div>
  {status}
</div>"""


def legend(total_seconds: float) -> str:
    return f"""
<div class="legend mono small"><span><span class="sq green"></span>CITED</span><span><span class="sq amber"></span>RETRIEVED ONLY</span>
  <span><span class="sq line"></span>SELECTED</span><span class="right muted">PIPELINE · {total_seconds:.1f} s</span></div>"""
