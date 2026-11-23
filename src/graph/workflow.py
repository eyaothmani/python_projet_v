"""Assemble the nodes into the LangGraph workflow.

detect_version -> classify_intent -> retrieve | retrieve_both -> generate_answer -> check_answer -> END
      |                                                                ^                 |
      +-> refuse_version -> END (version not indexed)                  +----- retry -----+
"""
from functools import lru_cache, partial

from langchain_core.language_models.chat_models import BaseChatModel
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from src.graph import answering, routing, versions
from src.graph.intent import LLMIntentRouter, keyword_intent
from src.graph.state import AssistantState
from src.llm import get_llm
from src.retrieval.context import retrieve_with_context

TOP_K = 5


def build_graph(
    llm: BaseChatModel,
    retrieve_fn: routing.RetrieveFn = retrieve_with_context,
    k: int = TOP_K,
    intent_fn: routing.IntentFn = keyword_intent,
) -> CompiledStateGraph:
    """Build the graph; the LLM, the retriever and the intent router are passed in so tests can use fakes."""
    graph = StateGraph(AssistantState)
    graph.add_node("detect_version", versions.detect_version)
    graph.add_node("refuse_version", versions.refuse_version)
    graph.add_node("classify_intent", partial(routing.classify_intent, intent_fn=intent_fn))
    graph.add_node("retrieve", partial(routing.retrieve_docs, retrieve_fn=retrieve_fn, k=k))
    graph.add_node("retrieve_both", partial(routing.retrieve_both_versions, retrieve_fn=retrieve_fn, k=k))
    graph.add_node("generate_answer", partial(answering.generate_answer, llm=llm))
    graph.add_node("check_answer", answering.check_answer)

    graph.add_edge(START, "detect_version")
    graph.add_conditional_edges("detect_version", versions.route_after_version, ["classify_intent", "refuse_version"])
    graph.add_edge("refuse_version", END)
    graph.add_conditional_edges("classify_intent", routing.route_by_intent, ["retrieve", "retrieve_both"])
    graph.add_edge("retrieve", "generate_answer")
    graph.add_edge("retrieve_both", "generate_answer")
    graph.add_edge("generate_answer", "check_answer")
    graph.add_conditional_edges("check_answer", answering.route_after_check, {"retry": "generate_answer", "done": END})
    return graph.compile()


@lru_cache(maxsize=1)
def get_graph() -> CompiledStateGraph:
    """Graph with the real LLM (from .env), the real retriever and the LLM intent router, built once."""
    llm = get_llm()
    return build_graph(llm, intent_fn=LLMIntentRouter(llm))
