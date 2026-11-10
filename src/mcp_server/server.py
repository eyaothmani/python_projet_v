"""MCP tools for searching and asking questions about Python documentation."""
import json

from mcp.server.fastmcp import FastMCP

from src.config import VERSIONS

mcp = FastMCP("Python Documentation Assistant")


def ask(question: str, version: str = "auto", intent: str | None = None,
        versions: list[str] | None = None) -> dict:
    from src.graph.runner import ask as run_assistant

    return run_assistant(question, version=version, intent=intent, versions=versions)


def retrieve(query: str, version: str, k: int = 5):
    from src.retrieval.retriever import retrieve as search_documents

    return search_documents(query, version, k)


def _json_text(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False)


@mcp.tool()
def search_documentation(query: str, version: str, k: int = 5) -> str:
    """Search indexed Python documentation for a query in one supported version."""
    if version not in VERSIONS:
        raise ValueError(f"Unsupported version {version!r}; choose from {VERSIONS}")

    documents = retrieve(query, version, k)
    results = []
    for document in documents:
        metadata = document.metadata
        results.append({
            "label": f"[{metadata['version']} | {metadata['module']} | {metadata['title']}]",
            "url": metadata["source_url"],
            "score": metadata["score"],
            "content": document.page_content,
        })
    return _json_text({"version": version, "results": results})


@mcp.tool()
def compare_versions(topic: str, version_a: str = "3.11", version_b: str = "3.12") -> str:
    """Compare how a topic is handled in two supported Python versions."""
    versions = [version_a, version_b]
    unsupported = [version for version in versions if version not in VERSIONS]
    if unsupported:
        raise ValueError(f"Unsupported version(s) {unsupported}; choose from {VERSIONS}")
    return _json_text(ask(topic, intent="compare", versions=versions))


@mcp.tool()
def find_troubleshooting_steps(error_or_problem: str, version: str = "auto") -> str:
    """Find troubleshooting guidance for a Python error or problem."""
    if version != "auto" and version not in VERSIONS:
        raise ValueError(f"Unsupported version {version!r}; choose from {VERSIONS} or 'auto'")
    return _json_text(ask(error_or_problem, version=version, intent="troubleshoot"))


if __name__ == "__main__":
    mcp.run(transport="stdio")
