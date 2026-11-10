"""Page frame: top bar, page header, query labels and footer."""
from html import escape

from app.components.common import spaced


def topbar(chunks: int) -> str:
    return f"""
<div class="topbar">
  <div class="brand"><span class="logo">&lt;/&gt;</span><b>VersionDocs</b><span class="sep"></span>
    <span class="mono small muted">PYTHON DOCUMENTATION · 3.11 / 3.12</span></div>
  <div class="status mono small"><span class="pulse"></span>INDEX SYNCED · {spaced(chunks)} CHUNKS</div>
</div>"""


def page_header() -> str:
    return """
<div class="crumbs mono small"><span class="muted">WORKSPACE</span> / <span class="accent">DOCUMENTATION SEARCH</span></div>
<div class="headline">Answers, within your version.</div>"""


def query_label(mode: str) -> str:
    tool = "compare_versions" if mode == "Compare" else "search_documentation"
    scope = "3.11 + 3.12" if mode == "Compare" else "one version"
    return f"""
<div class="tool-row"><span class="mono accent">&gt;_ {tool}</span>
  <span class="chips"><span class="chip mono">Scope: {scope}</span>
  <span class="chip ok mono">&#10003; Version filter on</span></span></div>"""


def query_hints() -> str:
    return """
<div class="hints"><span class="chip mono">Hybrid · vectors + BM25</span><span class="chip mono">Cited answers only</span>
  <span class="muted small">&#128274; Version checked before retrieval</span></div>"""


def footer(chunks: int, model: str) -> str:
    return f"""
<div class="footer mono small"><span><span class="dot"></span>All systems operational</span>
  <span class="muted">Index: {spaced(chunks)} chunks · Chroma + SQLite FTS5</span>
  <span class="muted">LLM: {escape(model)}</span><span class="muted">LangGraph · MCP ready</span></div>"""
