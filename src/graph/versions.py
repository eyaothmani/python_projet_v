"""Versions of a question: choose the one(s) to search, refuse a version that is not indexed, notice the others."""
import re

from src.config import VERSIONS
from src.graph.prompts import UNSUPPORTED_ANSWER
from src.graph.state import AssistantState

# A version written after "Python", "py", "version" or "release": "Python 3.13", "python3.10", "py 2.7".
# Bare numbers are not read as versions here, so round(3.14, 1) is not "Python 3.14".
NAMED_VERSION = re.compile(r"\b(?:python|py|version|release)\s*v?([23]\.\d{1,2})(?!\d)", re.IGNORECASE)


def mentioned_versions(question: str) -> list[str]:
    """Indexed versions written in the question, e.g. "in 3.12" -> ["3.12"]."""
    return [v for v in VERSIONS if re.search(rf"(?<![\d.]){re.escape(v)}(?![\d])", question)]


def other_versions(question: str) -> list[str]:
    """Python versions named in the question that are not indexed, e.g. "What is new in Python 3.13?" -> ["3.13"]."""
    return sorted({v for v in NAMED_VERSION.findall(question) if v not in VERSIONS})


def detect_version(state: AssistantState) -> AssistantState:
    """Choose the version(s): given by the caller, else selected, else named in the question, else the latest.
    A question that only names versions that are not indexed sets `unsupported` (the graph then refuses)."""
    if state.get("versions"):  # given by the caller (e.g. the compare_versions tool)
        return {}
    requested = state.get("requested_version", "auto")
    if requested in VERSIONS:
        return {"versions": [requested]}
    named, others = mentioned_versions(state["question"]), other_versions(state["question"])
    if others and not named:
        return {"versions": [], "unsupported": others}
    return {"versions": named or [VERSIONS[-1]]}


def route_after_version(state: AssistantState) -> str:
    """Conditional edge: a question about a version that is not indexed is refused without retrieval."""
    return "refuse_version" if state.get("unsupported") else "classify_intent"


def refuse_version(state: AssistantState) -> AssistantState:
    """Answer that the version is not covered (no retrieval, no LLM call)."""
    answer = UNSUPPORTED_ANSWER.format(asked=", ".join(state["unsupported"]), versions=" and ".join(VERSIONS))
    return {"answer": answer, "sources": [], "docs": [], "attempts": 0}


def version_notice(state: AssistantState) -> str:
    """Shown with the final answer when the question names a version that was not searched ("" otherwise),
    e.g. 3.11 selected but "3.12" in the question, or "Python 3.10" (not indexed) next to "3.12"."""
    searched = state.get("versions", [])
    named = mentioned_versions(state["question"]) + other_versions(state["question"])
    ignored = [v for v in named if v not in searched]
    if not ignored or state.get("unsupported"):  # a refusal already says which version is not covered
        return ""
    hint = " Choose 'auto' or Compare to search it." if set(ignored) & set(VERSIONS) else ""
    return (f"The question names Python {', '.join(ignored)}, but only Python {' and '.join(searched)} was searched "
            f"(indexed versions: {', '.join(VERSIONS)}).{hint}")
