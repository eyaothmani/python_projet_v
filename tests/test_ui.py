"""Tests for the HTML building blocks of the web interface."""
from app.components.answer import source_card
from app.components.checks import check_panel
from app.components.common import group_sources
from app.components.frame import footer, topbar
from app.components.inspector import inspector_source
from app.components.trace import trace_panel

SOURCE = {"label": "[3.12 | asyncio | Task Groups]", "version": "3.12", "module": "asyncio",
          "section": "Coroutines and Tasks > Task Groups", "url": "https://docs.python.org/3.12/library/asyncio-task.html",
          "section_id": "3.12/library/asyncio-task#task-groups", "cited": True}


def test_sources_are_grouped_by_documentation_type():
    whatsnew = {**SOURCE, "section_id": "3.12/whatsnew/3.12#pep-701", "cited": False}
    groups = group_sources([SOURCE, whatsnew])
    assert list(groups) == ["library", "tutorial", "whatsnew"]
    assert [len(g) for g in groups.values()] == [1, 0, 1]


def test_card_escapes_text_and_shows_citation_status():
    risky = {**SOURCE, "section": "Coroutines > <script>alert(1)</script>"}
    html = source_card(risky, selected=False, delay=0)
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert "Cited in the answer" in html


def test_trace_summaries():
    trace = [{"node": "detect_version", "seconds": 0.0, "update": {"versions": ["3.12"]}},
             {"node": "check_answer", "seconds": 0.1, "update": {"feedback": "no citation"}}]
    html = trace_panel(trace, running=False)
    assert "3.12" in html and "RETRY" in html and "DONE" in html
    assert "running" in trace_panel([], running=True)


def test_check_panel_reports_a_corrected_answer():
    state = {"answer": "Use it [3.12 | asyncio | Task Groups].", "sources": [SOURCE], "versions": ["3.12"],
             "attempts": 2, "docs": ["x"]}
    html = check_panel(state)
    assert "Corrected once" in html and "1 cited" in html


def test_unverified_answer_is_never_shown_as_passed():
    state = {"answer": "No citation.", "sources": [{**SOURCE, "cited": False}], "versions": ["3.12"],
             "attempts": 2, "docs": ["x"], "unresolved": "no statement cites a source label"}
    html = check_panel(state)
    assert "Not verified" in html and "accepted by" not in html and "Why the answer was not accepted" in html
    trace = trace_panel([{"node": "check_answer", "seconds": 0.0, "update": {"feedback": "", "unresolved": "x"}}],
                        running=False)
    assert "NOT VERIFIED" in trace and "PASS" not in trace


def test_status_labels_follow_the_real_index():
    assert "INDEX EMPTY" in topbar(0) and "READY" not in topbar(0)
    assert "INDEX READY · 2 424 CHUNKS" in topbar(2424)
    assert "Index empty" in footer(0, "m") and "operational" not in footer(2424, "m")
    assert "200 OK" not in inspector_source(SOURCE, "Title\n\nText", 0.03)
