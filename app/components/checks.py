"""The four checks of check_answer, recomputed on the final answer for display."""
from html import escape

from src.graph.citations import cited_versions, has_explanation, is_refusal

ACCEPTED = ('<div class="verdict okbox"><b>Answer accepted by check_answer</b><br>'
            '<span class="small">All 4 checks satisfied on the first attempt.</span></div>')
CORRECTED = ('<div class="verdict warn"><b>Corrected once by check_answer</b><br>'
             '<span class="small">The first answer was rejected; this is the second attempt.</span></div>')
REFUSED = ('<div class="verdict info"><b>Refused: nothing relevant in the documentation</b><br>'
           '<span class="small">The assistant does not invent an answer.</span></div>')
NOT_INDEXED = ('<div class="verdict info"><b>Refused: version not indexed</b><br>'
               '<span class="small">The question is about a Python version this assistant has no documentation for.</span></div>')
NOT_VERIFIED = ('<div class="verdict warn"><b>Not verified by check_answer</b><br>'
                '<span class="small">After 2 attempts the answer still breaks a rule: {reason}.</span></div>')


def checks(state: dict) -> list[tuple[str, str, bool]]:
    """(check, value shown, passed) for each rule of check_answer."""
    answer = state["answer"]
    cited = sum(s["cited"] for s in state["sources"])
    wrong = sorted({v for v in cited_versions(answer) if v not in state["versions"]})
    refused, explained = is_refusal(answer), has_explanation(answer)
    return [
        ("Explains, not only labels", "yes" if explained else "labels only", explained or refused),
        ("At least one source cited", f"{cited} cited", cited > 0 or refused),
        ("Only the version asked", "none other" if not wrong else ", ".join(wrong), not wrong),
        ("No refusal despite passages", "refused" if refused else "answered", not refused or not state.get("docs")),
    ]


def check_panel(state: dict) -> str:
    rows = "".join(f"""<div class="check"><span class="{'ok' if ok else 'bad'}">{'&#10003;' if ok else '&#10007;'}</span>
      <span>{name}</span><span class="mono small muted">{escape(value)}</span></div>""" for name, value, ok in checks(state))
    if state.get("unsupported"):
        box = NOT_INDEXED
    elif state.get("unresolved"):
        box = NOT_VERIFIED.format(reason=escape(state["unresolved"]))
    elif state.get("attempts", 1) > 1:
        box = CORRECTED
    elif is_refusal(state["answer"]):
        box = REFUSED
    else:
        box = ACCEPTED
    why = "Why the answer was not accepted" if state.get("unresolved") else "Why the answer was accepted"
    return f"""
<div class="insp-row mono small"><span>check_answer</span><span class="muted">EVALUATED LIVE</span></div>
{box}<div class="why small muted">{why}</div>{rows}"""
