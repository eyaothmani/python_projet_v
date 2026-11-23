"""Inspector: header, empty state and the metadata of the selected source."""
from html import escape

from app.components.common import doc_type, page_name, version_chip

EXCERPT_CHARS = 280


def inspector_head() -> str:
    return '<div class="insp-head"><span>&#9638; Source &amp; Answer Inspector</span></div>'


def inspector_empty() -> str:
    return """<div class="insp-empty muted">Ask a question: the sources, the checks of
<span class="mono">check_answer</span> and the live pipeline trace appear here.</div>"""


def inspector_source(source: dict, text: str, score: float | None) -> str:
    """Metadata, location and excerpt of one retrieved section."""
    excerpt = text.split("\n\n", 1)[-1][:EXCERPT_CHARS].strip()
    status = ('<span class="chip ok mono">CITED</span>' if source["cited"]
              else '<span class="chip warn mono">RETRIEVED ONLY</span>')
    page = page_name(source["section_id"])
    cells = [("VERSION", source["version"]), ("DOC TYPE", doc_type(source["section_id"])),
             ("MODULE", source["module"]), ("RRF SCORE", f"{score:.4f}" if score is not None else "-")]
    grid = "".join(f'<div><div class="k mono">{k}</div><div class="v">{escape(str(v))}</div></div>' for k, v in cells)
    return f"""
<div class="insp-row mono small"><span>Selected source</span><span class="muted">{escape(source["section_id"])}</span></div>
<div class="chips">{version_chip(source["version"])}<span class="chip mono">{escape(page)}</span>{status}</div>
<div class="insp-title">{escape(source["section"].split(" > ")[-1])}</div>
<div class="small muted">&#128193; {escape(source["version"] + " / " + page + " / " + source["section"])}</div>
<div class="grid">{grid}</div>
<div class="excerpt small">{escape(excerpt)}…</div>"""
