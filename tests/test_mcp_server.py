"""Tests for the MCP server through a real in-memory MCP client session (fake retriever and pipeline)."""
from src.mcp_server import server
from tests.fakes_mcp import call, data_of, fake_ask, fake_retrieve


def test_server_exposes_three_tools(monkeypatch):
    monkeypatch.setattr(server, "retrieve", fake_retrieve)
    tools, _ = call("search_documentation", {"query": "q", "version": "3.12"})
    assert {t.name for t in tools.tools} == {
        "search_documentation", "compare_versions", "find_troubleshooting_steps"}


def test_search_documentation_output(monkeypatch):
    monkeypatch.setattr(server, "retrieve", fake_retrieve)
    _, result = call("search_documentation", {"query": "batches", "version": "3.12", "k": 2})
    assert not result.isError
    data = data_of(result)
    assert data["version"] == "3.12"
    assert len(data["results"]) == 2
    assert data["results"][0]["label"] == "[3.12 | itertools | Itertool Functions]"
    assert data["results"][0]["url"].startswith("https://docs.python.org/3.12/")


def test_unknown_version_is_an_error(monkeypatch):
    monkeypatch.setattr(server, "retrieve", fake_retrieve)
    _, result = call("search_documentation", {"query": "q", "version": "2.7"})
    assert result.isError
    assert "Unsupported version" in result.content[0].text


def test_main_loads_the_embedding_model_before_serving(monkeypatch):
    from src.retrieval import vector

    calls = []
    monkeypatch.setattr(vector, "get_store", lambda: calls.append("load model"))
    monkeypatch.setattr(server.mcp, "run", lambda transport: calls.append(f"serve {transport}"))
    server.main()
    assert calls == ["load model", "serve stdio"]  # loading torch after stdio starts deadlocks on Windows


def test_out_of_range_k_is_an_error(monkeypatch):
    monkeypatch.setattr(server, "retrieve", fake_retrieve)
    for k in (0, 10**9):
        _, result = call("search_documentation", {"query": "q", "version": "3.12", "k": k})
        assert result.isError
        assert "k must be between" in result.content[0].text


def test_llm_tools_pass_intent_and_versions(monkeypatch):
    monkeypatch.setattr(server, "ask", fake_ask)
    _, result = call("compare_versions", {"topic": "f-strings"})
    assert data_of(result)["versions"] == ["3.11", "3.12"]
    assert data_of(result)["answer"] == "compare answer"

    _, result = call("find_troubleshooting_steps", {"error_or_problem": "err", "version": "3.11"})
    assert data_of(result)["answer"] == "troubleshoot answer"
    assert data_of(result)["sources"][0]["cited"] is True
    assert "docs" not in data_of(result)
