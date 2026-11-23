"""The whole web page run by streamlit.testing, with the fake graph (no embedding model, no LLM)."""
import pytest
from streamlit.testing.v1 import AppTest

from app import pipeline
from src.config import ROOT_DIR
from src.graph.runner import run_with_trace
from tests.fakes_graph import CITED, make_graph


@pytest.fixture
def page(monkeypatch):
    monkeypatch.setattr(pipeline, "load_pipeline", lambda: None)
    monkeypatch.setattr(pipeline, "index_size", lambda: 2424)
    monkeypatch.setattr(pipeline, "run_with_trace", lambda question, **kw: run_with_trace(question, graph=make_graph(), **kw))
    return AppTest.from_file(str(ROOT_DIR / "app" / "streamlit_app.py"), default_timeout=60).run()


def ask(page: AppTest, question: str, version: str = "auto") -> AppTest:
    page.text_input[0].input(question)
    page.selectbox[0].select(version)
    return next(b for b in page.button if b.label == "Search →").click().run()


def test_a_question_shows_the_cited_answer_and_inspect_selects_a_source(page):
    assert not page.exception and "INDEX READY" in page.markdown[1].value
    ask(page, "How do I use a task group?", "3.12")
    assert not page.exception and any(CITED in m.value for m in page.markdown)
    inspect = [b for b in page.button if b.label == "Inspect →"]
    inspect[1].click().run()
    assert page.session_state["selected"] == "3.12/library/asyncio-task#s1"


def test_a_version_named_but_not_searched_is_shown_and_an_unknown_one_is_refused(page):
    ask(page, "Task groups in 3.11?", "3.12")
    assert "Choose 'auto' or Compare" in page.warning[0].value
    ask(page, "What is new in Python 3.13?")
    assert any("Python 3.13 is not covered" in m.value for m in page.markdown)
    assert any("Refused: version not indexed" in m.value for m in page.markdown)
