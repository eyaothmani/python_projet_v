"""Tests of the nodes before generation: version, intent and the retrieval branch."""
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from src.graph.intent import LLMIntentRouter, keyword_intent
from src.graph.routing import classify_intent
from src.graph.runner import ask
from src.graph.versions import detect_version, mentioned_versions
from tests.fakes_graph import BrokenLLM, fake_retrieve, make_graph


def test_version_detection():
    assert mentioned_versions("What changed in 3.12?") == ["3.12"]
    assert mentioned_versions("Python 3.111 or 13.12") == []
    assert detect_version({"question": "x in 3.11", "requested_version": "3.12"}) == {"versions": ["3.12"]}
    assert detect_version({"question": "x in 3.11", "requested_version": "auto"}) == {"versions": ["3.11"]}
    assert detect_version({"question": "no version", "requested_version": "auto"}) == {"versions": ["3.12"]}


def test_intent_classification():
    def classify(question, versions=("3.12",)):
        return classify_intent({"question": question, "versions": list(versions)}, keyword_intent)["intent"]

    assert classify("How do I use pathlib?") == "search"
    assert classify("What changed in typing?") == "compare"
    assert classify("I get a KeyError") == "troubleshoot"
    assert classify("x", versions=("3.11", "3.12")) == "compare"  # two versions always mean compare


def test_llm_router_and_keyword_fallback():
    assert LLMIntentRouter(FakeListChatModel(responses=["<think>hmm</think>Compare"]))("What is new?") == "compare"
    assert LLMIntentRouter(FakeListChatModel(responses=["no idea"]))("I get an error") == "troubleshoot"
    assert LLMIntentRouter(BrokenLLM())("What changed in typing?") == "compare"


def test_search_uses_only_the_selected_version():
    result = ask("How do I use a task group?", version="3.11",
                 graph=make_graph("Use a TaskGroup 【3.11 | asyncio | Task Groups】."))
    assert fake_retrieve.calls == ["3.11"]
    assert result["intent"] == "search"
    assert all(s["version"] == "3.11" for s in result["sources"])
    # 【...】 citations are normalized to [...] and detected as cited
    assert result["answer"] == "Use a TaskGroup [3.11 | asyncio | Task Groups]."
    assert result["sources"][0]["label"] == "[3.11 | asyncio | Task Groups]"
    assert result["sources"][0]["cited"]
    assert result["attempts"] == 1  # accepted by check_answer, no retry


def test_compare_retrieves_both_versions():
    result = ask("Compare task groups", intent="compare", graph=make_graph())
    assert fake_retrieve.calls == ["3.11", "3.12"]
    assert {s["version"] for s in result["sources"]} == {"3.11", "3.12"}
