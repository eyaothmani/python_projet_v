"""Graph nodes before generation: choose the version(s), classify the intent, retrieve passages."""
import re
from typing import Callable

from langchain_core.documents import Document

from src.config import VERSIONS
from src.graph.state import AssistantState

RetrieveFn = Callable[[str, str, int], list[Document]]
IntentFn = Callable[[str], str]


def mentioned_versions(question: str) -> list[str]:
    """Versions written in the question, e.g. "in 3.12" -> ["3.12"]."""
    return [v for v in VERSIONS if re.search(rf"(?<![\d.]){re.escape(v)}(?![\d])", question)]


def detect_version(state: AssistantState) -> AssistantState:
    """Choose the version(s) to search: explicit choice, else versions named in the question, else latest."""
    if state.get("versions"):  # already given by the caller (e.g. the compare_versions tool)
        return {}
    requested = state.get("requested_version", "auto")
    if requested in VERSIONS:
        return {"versions": [requested]}
    return {"versions": mentioned_versions(state["question"]) or [VERSIONS[-1]]}


def classify_intent(state: AssistantState, intent_fn: IntentFn) -> AssistantState:
    """search, compare or troubleshoot. Keeps an intent given by the caller; two versions mean compare."""
    if state.get("intent"):
        return {}
    if len(state["versions"]) > 1:
        return {"intent": "compare"}
    return {"intent": intent_fn(state["question"])}


def route_by_intent(state: AssistantState) -> str:
    """Conditional edge: comparisons need chunks from both versions."""
    return "retrieve_both" if state["intent"] == "compare" else "retrieve"


def retrieve_docs(state: AssistantState, retrieve_fn: RetrieveFn, k: int) -> AssistantState:
    """Retrieve the top k chunks of the selected version."""
    return {"docs": retrieve_fn(state["question"], state["versions"][0], k)}


def retrieve_both_versions(state: AssistantState, retrieve_fn: RetrieveFn, k: int) -> AssistantState:
    """Retrieve chunks from two versions (the two chosen ones, or all supported versions)."""
    versions = state["versions"] if len(state["versions"]) == 2 else VERSIONS
    per_version = max(1, (k + 1) // 2)
    docs = [doc for v in versions for doc in retrieve_fn(state["question"], v, per_version)]
    return {"versions": versions, "docs": docs}
