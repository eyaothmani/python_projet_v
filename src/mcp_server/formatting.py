"""Helpers of the MCP server: version checks and JSON formatting of search results."""
import json

from src.config import VERSIONS


ANSWER_KEYS = ("question", "intent", "versions", "answer", "sources", "unresolved", "notice")
MAX_K = 20  # largest number of passages a client may ask for


def json_text(data: dict) -> str:
    return json.dumps(data, ensure_ascii=False)


def answer_payload(state: dict) -> dict:
    """Keep only the JSON-friendly keys of the final graph state (`docs` holds Document objects)."""
    return {key: state[key] for key in ANSWER_KEYS if key in state}


def check_version(version: str, allow_auto: bool = False) -> None:
    """Raise ValueError when the version is not supported."""
    if allow_auto and version == "auto":
        return
    if version not in VERSIONS:
        suffix = " or 'auto'" if allow_auto else ""
        raise ValueError(f"Unsupported version {version!r}; choose from {VERSIONS}{suffix}")


def check_k(k: int) -> None:
    """Raise ValueError when the number of passages is out of range."""
    if not 1 <= k <= MAX_K:
        raise ValueError(f"k must be between 1 and {MAX_K}, got {k}")


def format_passage(document) -> dict:
    """One retrieved passage as a small JSON-friendly dict."""
    metadata = document.metadata
    return {
        "label": f"[{metadata['version']} | {metadata['module']} | {metadata['title']}]",
        "url": metadata["source_url"],
        "score": metadata["score"],
        "content": document.page_content,
    }
