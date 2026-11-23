"""Tests of generate_answer + check_answer: the retry loop, the trace and the no-context case."""
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from src.graph.runner import ask, run_with_trace
from src.graph.workflow import build_graph
from tests.fakes_graph import CITED, make_graph


def test_answer_without_citation_is_retried_once():
    result = ask("How do I use a task group?", version="3.12", graph=make_graph("Use a TaskGroup.", CITED))
    assert result["attempts"] == 2
    assert result["answer"] == CITED
    assert result["feedback"] == ""


def test_retry_stops_after_the_second_attempt():
    result = ask("Task groups?", version="3.12", graph=make_graph("No citation.", "Still no citation.", CITED))
    assert result["attempts"] == 2
    assert result["answer"] == "Still no citation."
    assert result["unresolved"] == "no statement cites a source label from the context"  # kept, but flagged


def test_accepted_answers_and_second_refusals_are_not_flagged():
    assert ask("Task groups?", version="3.12", graph=make_graph(CITED))["unresolved"] == ""
    refusal = "I don't know based on the Python 3.12 documentation."
    result = ask("Weather in Tunis?", version="3.12", graph=make_graph(refusal, refusal))
    assert result["attempts"] == 2 and result["unresolved"] == ""


def test_refusal_with_retrieved_context_gets_a_second_chance():
    graph = make_graph("I don't know based on the Python 3.12 documentation.", CITED)
    result = ask("How do I use a task group?", version="3.12", graph=graph)
    assert result["attempts"] == 2
    assert result["answer"] == CITED


def test_wrong_version_citation_is_retried():
    graph = make_graph("Use a TaskGroup [3.11 | asyncio | Task Groups] and [3.12 | asyncio | Task Groups].", CITED)
    result = ask("How do I use a task group?", version="3.12", graph=graph)
    assert result["attempts"] == 2
    assert result["answer"] == CITED


def test_trace_lists_every_node_in_order_and_matches_ask():
    seen = []
    state, trace = run_with_trace("How do I use a task group?", version="3.12", graph=make_graph("Use a TaskGroup.", CITED),
                                  on_step=lambda t: seen.append(len(t)))
    assert [step["node"] for step in trace] == [
        "detect_version", "classify_intent", "retrieve", "generate_answer", "check_answer",
        "generate_answer", "check_answer"]  # the retry is visible in the trace
    assert seen == list(range(1, len(trace) + 1))  # the UI is notified after every node
    assert state["answer"] == CITED
    assert all(step["seconds"] >= 0 for step in trace)


def test_no_context_answers_i_dont_know_without_calling_the_llm():
    graph = build_graph(FakeListChatModel(responses=[]), retrieve_fn=lambda q, v, k: [])
    result = ask("Anything?", version="3.12", graph=graph)
    assert result["answer"].startswith("I don't know")
    assert result["sources"] == []
