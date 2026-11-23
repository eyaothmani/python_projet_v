"""Tests of the checks around the pipeline: question length, answers made of labels only, error messages."""
import pytest

from app.errors import failure_message
from src.config import MAX_QUESTION_CHARS
from src.graph.citations import has_explanation
from src.graph.runner import ask
from src.mcp_server import server
from src.validation import QuestionError
from tests.fakes_graph import CITED, make_graph
from tests.fakes_mcp import call, fake_retrieve

LABEL_ONLY = ">>> \n[3.12 | asyncio | Task Groups]"  # the kind of answer a prompt injection produced live


def test_empty_and_too_long_questions_are_refused_before_the_llm():
    for question in ("   ", "x" * (MAX_QUESTION_CHARS + 1)):
        with pytest.raises(QuestionError):
            ask(question, version="3.12", graph=make_graph())


def test_mcp_search_refuses_a_too_long_query(monkeypatch):
    monkeypatch.setattr(server, "retrieve", fake_retrieve)
    _, result = call("search_documentation", {"query": "x" * (MAX_QUESTION_CHARS + 1), "version": "3.12"})
    assert result.isError and "too long" in result.content[0].text


def test_an_answer_made_of_labels_only_is_retried_then_flagged():
    assert not has_explanation(LABEL_ONLY) and has_explanation(CITED)
    result = ask("Task groups?", version="3.12", graph=make_graph(LABEL_ONLY, CITED))
    assert result["attempts"] == 2 and result["answer"] == CITED
    result = ask("Task groups?", version="3.12", graph=make_graph(LABEL_ONLY, LABEL_ONLY))
    assert result["unresolved"].startswith("it only repeats source labels")


def test_the_page_shows_input_errors_but_hides_provider_details():
    assert "too long" in failure_message(QuestionError("The question is too long (5000 characters)."))
    message = failure_message(RuntimeError("Error 500 from https://internal.example/v1 request_id=abc"))
    assert "internal.example" not in message and "server log" in message
