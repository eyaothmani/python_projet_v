"""Tests of the version node: versions that are not indexed, and versions named but not searched."""
from src.graph.runner import ask, run_with_trace
from src.graph.versions import other_versions
from tests.fakes_graph import fake_retrieve, make_graph


def test_only_named_versions_are_read_as_python_versions():
    assert other_versions("What is new in Python 3.13?") == ["3.13"]
    assert other_versions("Upgrading from python2.7 or Py 3.9.1") == ["2.7", "3.9"]
    assert other_versions("round(3.14, 1) in Python 3.12") == []  # 3.14 is a number, 3.12 is indexed


def test_a_question_about_a_version_that_is_not_indexed_is_refused_without_retrieval():
    state, trace = run_with_trace("What is new in Python 3.13?", graph=make_graph("never used"))
    assert state["answer"].startswith("I don't know: Python 3.13 is not covered")
    assert fake_retrieve.calls == [] and state["sources"] == []
    assert [step["node"] for step in trace] == ["detect_version", "refuse_version"]


def test_a_version_named_but_not_searched_gives_a_notice():
    mixed = ask("How do I use match in Python 3.10 or 3.12?", graph=make_graph())
    assert mixed["versions"] == ["3.12"] and "names Python 3.10" in mixed["notice"]
    chosen = ask("Task groups in 3.11?", version="3.12", graph=make_graph())  # the selected version wins
    assert chosen["versions"] == ["3.12"] and "Choose 'auto' or Compare" in chosen["notice"]
    compare = ask("f-strings in Python 3.13", intent="compare", versions=["3.11", "3.12"], graph=make_graph())
    assert compare["notice"].startswith("The question names Python 3.13")
    assert "notice" not in ask("Task groups in 3.12?", graph=make_graph())
