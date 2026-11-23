"""Retrieval benchmark: Recall@k and MRR of the ranked sections, for each answerable question (no LLM)."""
from typing import Callable

from langchain_core.documents import Document

from src.evaluation.metrics import recall_at_k, reciprocal_rank
from src.evaluation.questions import Question
from src.retrieval.retriever import retrieve

KS = (1, 3, 5)  # the assistant gives the LLM the top 5 sections
CANDIDATES = 20  # chunks retrieved before keeping the ranking of distinct sections
METRICS = [f"recall@{k}" for k in KS] + ["mrr", "wrong_version_chunks"]

SearchFn = Callable[..., list[Document]]


def ranked_sections(docs: list[Document]) -> list[str]:
    """Distinct section ids, best first (vector search returns chunks: several can come from one section)."""
    return list(dict.fromkeys(doc.metadata["section_id"] for doc in docs))


def evaluate_question(question: Question, mode: str, search: SearchFn = retrieve) -> dict:
    """Scores of one question in one retrieval mode."""
    docs = search(question.question, question.version, CANDIDATES, mode=mode)
    ranking, relevant = ranked_sections(docs), set(question.expected_sections)
    row = {"id": question.id, "type": question.type, "mode": mode}
    row |= {f"recall@{k}": recall_at_k(ranking, relevant, k) for k in KS}
    row["mrr"] = round(reciprocal_rank(ranking, relevant), 4)
    row["wrong_version_chunks"] = sum(doc.metadata["version"] != question.version for doc in docs)
    row["top_sections"] = " | ".join(ranking[:max(KS)])
    return row


def evaluate_retrieval(questions: list[Question], mode: str, search: SearchFn = retrieve) -> list[dict]:
    """One row per answerable question (out-of-scope questions have no expected section)."""
    return [evaluate_question(q, mode, search) for q in questions if q.answerable]
