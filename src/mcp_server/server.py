"""MCP tools for searching and asking questions about Python documentation."""
from mcp.server.fastmcp import FastMCP

from src.mcp_server.formatting import answer_payload, check_k, check_version, format_passage, json_text
from src.validation import check_question

mcp = FastMCP("Python Documentation Assistant")


def ask(question: str, version: str = "auto", intent: str | None = None, versions: list[str] | None = None) -> dict:
    from src.graph.runner import ask as run_assistant

    return run_assistant(question, version=version, intent=intent, versions=versions)


def retrieve(query: str, version: str, k: int = 5):
    from src.retrieval.retriever import retrieve as search_documents

    return search_documents(query, version, k)


@mcp.tool()
def search_documentation(query: str, version: str, k: int = 5) -> str:
    """Search indexed Python documentation for a query in one supported version."""
    check_question(query)
    check_version(version)
    check_k(k)
    documents = retrieve(query, version, k)
    return json_text({"version": version, "results": [format_passage(d) for d in documents]})


@mcp.tool()
def compare_versions(topic: str, version_a: str = "3.11", version_b: str = "3.12") -> str:
    """Compare how a topic is handled in two supported Python versions."""
    versions = [version_a, version_b]
    for version in versions:
        check_version(version)
    return json_text(answer_payload(ask(topic, intent="compare", versions=versions)))


@mcp.tool()
def find_troubleshooting_steps(error_or_problem: str, version: str = "auto") -> str:
    """Find troubleshooting guidance for a Python error or problem."""
    check_version(version, allow_auto=True)
    return json_text(answer_payload(ask(error_or_problem, version=version, intent="troubleshoot")))


def main() -> None:
    """Load torch and the embedding model, then serve over stdio.

    The order matters: on Windows, loading torch once the stdio transport reads stdin deadlocks
    (the first tool call never returns)."""
    from src.retrieval.vector import get_store

    get_store()
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
