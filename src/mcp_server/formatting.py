"""Helpers of the MCP server: version checks and JSON formatting of search results."""
import json

from src.config import VERSIONS


def json_text(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False)


def check_version(version: str, allow_auto: bool = False) -> None:
    """Raise ValueError when the version is not supported."""
    if allow_auto and version == "auto":
        return
    if version not in VERSIONS:
        suffix = " or 'auto'" if allow_auto else ""
        raise ValueError(f"Unsupported version {version!r}; choose from {VERSIONS}{suffix}")


def format_passage(document) -> dict:
    """One retrieved passage as a small JSON-friendly dict."""
    metadata = document.metadata
    return {
        "label": f"[{metadata['version']} | {metadata['module']} | {metadata['title']}]",
        "url": metadata["source_url"],
        "score": metadata["score"],
        "content": document.page_content,
    }
