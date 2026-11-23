"""Run the graph: `ask` returns the final state, `run_with_trace` also times every node (for the UI)."""
import time
from typing import Callable

from langgraph.graph.state import CompiledStateGraph

from src.graph.state import AssistantState
from src.graph.versions import version_notice
from src.graph.workflow import get_graph
from src.validation import check_question


def initial_state(question: str, version: str, intent: str | None, versions: list[str] | None) -> AssistantState:
    """Input of the graph. `intent` and `versions` are optional overrides (used by the UI and MCP tools)."""
    check_question(question)
    state: AssistantState = {"question": question, "requested_version": version}
    if intent:
        state["intent"] = intent
    if versions:
        state["versions"] = versions
    return state


def ask(question: str, version: str = "auto", intent: str | None = None, versions: list[str] | None = None,
        graph: CompiledStateGraph | None = None) -> AssistantState:
    """Run the pipeline and return the final state."""
    return with_notice((graph or get_graph()).invoke(initial_state(question, version, intent, versions)))


def with_notice(state: AssistantState) -> AssistantState:
    """Add `notice` to the final state when the question names a version that was not searched."""
    notice = version_notice(state)
    return {**state, "notice": notice} if notice else state


def run_with_trace(question: str, version: str = "auto", intent: str | None = None,
                   versions: list[str] | None = None, graph: CompiledStateGraph | None = None,
                   on_step: Callable[[list[dict]], None] | None = None) -> tuple[AssistantState, list[dict]]:
    """Run the pipeline node by node (LangGraph streaming) and time each step.

    Returns the final state and the trace: one {"node", "seconds", "update"} per executed node.
    `on_step` is called with the trace after every node, so the UI can show progress live.
    """
    state = initial_state(question, version, intent, versions)
    trace: list[dict] = []
    last = time.perf_counter()
    for update in (graph or get_graph()).stream(state, stream_mode="updates"):
        for node, changes in update.items():
            now = time.perf_counter()
            state.update(changes or {})
            trace.append({"node": node, "seconds": round(now - last, 2), "update": changes or {}})
            last = now
            if on_step:
                on_step(trace)
    return with_notice(state), trace
