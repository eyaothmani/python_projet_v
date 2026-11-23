"""Graph nodes of the answer: generate it, check it, and send it back once when it is not acceptable."""
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from src.graph.citations import cited_versions, has_explanation, is_refusal, normalize_citations, strip_reasoning
from src.graph.prompts import INTENT_RULES, NO_ANSWER, RETRY_RULE, SYSTEM_PROMPT
from src.graph.sources import build_context, list_sources
from src.graph.state import AssistantState

MAX_ATTEMPTS = 2  # first answer + at most one corrected answer


def generate_answer(state: AssistantState, llm: BaseChatModel) -> AssistantState:
    """Ask the LLM to answer from the retrieved context only, with citations (and the reason of a retry)."""
    versions = " and ".join(state["versions"])
    attempts = state.get("attempts", 0) + 1
    if not state.get("docs"):
        return {"answer": NO_ANSWER.format(versions=versions), "sources": [], "attempts": attempts}
    system = SYSTEM_PROMPT.format(versions=versions, intent_rule=INTENT_RULES[state["intent"]])
    if state.get("feedback"):
        system += "\n" + RETRY_RULE.format(feedback=state["feedback"])
    user = f"Context:\n{build_context(state['docs'])}\n\nQuestion: {state['question']}"
    response = llm.invoke([SystemMessage(content=system), HumanMessage(content=user)])
    answer = normalize_citations(strip_reasoning(response.content))
    return {"answer": answer, "sources": list_sources(state["docs"], answer), "attempts": attempts}


def answer_problem(state: AssistantState) -> str:
    """The rule the answer breaks, as told to the LLM on a retry ("" when it follows them all)."""
    answer = state["answer"]
    wrong_versions = sorted({v for v in cited_versions(answer) if v not in state["versions"]})
    if is_refusal(answer):
        return ("you said you don't know although documentation passages were retrieved: answer with what "
                "they support, and refuse again only if they contain nothing relevant")
    if not has_explanation(answer):
        return "it only repeats source labels: answer the question in words, from the context"
    if not any(source["cited"] for source in state["sources"]):
        return "no statement cites a source label from the context"
    if wrong_versions:
        return f"it cites Python {', '.join(wrong_versions)}, which is not the version asked"
    return ""


def check_answer(state: AssistantState) -> AssistantState:
    """Validate the answer; a non-empty `feedback` sends it back to generate_answer (once).

    Once the retry is used up the answer is kept, and `unresolved` tells which rule it still breaks
    (a second refusal is final: the passages may really contain nothing relevant)."""
    if not state.get("docs"):
        return {"feedback": "", "unresolved": ""}
    problem = answer_problem(state)
    if state["attempts"] < MAX_ATTEMPTS:
        return {"feedback": problem, "unresolved": ""}
    return {"feedback": "", "unresolved": "" if is_refusal(state["answer"]) else problem}


def route_after_check(state: AssistantState) -> str:
    """Conditional edge: retry the generation when check_answer found a problem."""
    return "retry" if state.get("feedback") else "done"
