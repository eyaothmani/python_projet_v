"""Generation benchmark: score each answer of the full pipeline with simple checks (no LLM judge)."""
from src.evaluation.metrics import cited_versions, is_refusal, keyword_coverage
from src.evaluation.questions import Question

METRICS = ["has_citation", "cites_expected", "keyword_coverage", "false_refusal", "correct_refusal",
           "wrong_version_citations", "intent_ok", "attempts", "seconds"]


def ask_args(question: Question) -> dict:
    """How a question is asked: comparisons name both versions themselves, the others use their version."""
    return {"version": "auto" if question.type == "comparison" else question.version}


def score_answer(question: Question, state: dict, seconds: float) -> dict:
    """Scores of one answer. Answerable questions: citations, keywords, false refusal and intent;
    out-of-scope questions: whether the assistant refused."""
    answer = state["answer"]
    cited = {source["section_id"] for source in state["sources"] if source["cited"]}
    refused = is_refusal(answer)
    row = {"id": question.id, "type": question.type, "intent": state.get("intent", ""),
           "attempts": state.get("attempts", 0), "seconds": round(seconds, 1),
           "wrong_version_citations": sum(v not in state["versions"] for v in cited_versions(answer))}
    if question.answerable:
        row |= {"has_citation": float(bool(cited)), "cites_expected": float(bool(cited & set(question.expected_sections))),
                "keyword_coverage": round(keyword_coverage(answer, question.keywords), 3),
                "false_refusal": float(refused), "intent_ok": float(state.get("intent") == question.intent)}
    else:
        row["correct_refusal"] = float(refused)
    return row | {"unresolved": state.get("unresolved", ""), "answer": answer}
