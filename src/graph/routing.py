"""Graph nodes between the version and the generation: classify the intent, retrieve passages."""
from typing import Callable

from langchain_core.documents import Document

from src.config import VERSIONS
from src.graph.state import AssistantState

RetrieveFn = Callable[[str, str, int], list[Document]]
IntentFn = Callable[[str], str]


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
