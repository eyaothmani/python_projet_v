"""Metrics for retrieval rankings and generated answers."""
from collections.abc import Iterable, Sequence

from src.graph.citations import cited_versions, is_refusal, normalize_text

__all__ = [
    "cited_versions",
    "is_refusal",
    "keyword_coverage",
    "recall_at_k",
    "reciprocal_rank",
]


def recall_at_k(retrieved: Sequence[str], relevant: set[str], k: int) -> float:
    """Return whether the top-k retrieved items contain any relevant item."""
    return float(bool(set(retrieved[:max(k, 0)]) & relevant))


def reciprocal_rank(retrieved: Sequence[str], relevant: set[str]) -> float:
    """Return the reciprocal rank of the first relevant retrieved item, or zero."""
    for rank, item in enumerate(retrieved, start=1):
        if item in relevant:
            return 1.0 / rank
    return 0.0


def keyword_coverage(answer: str, keywords: Iterable[str]) -> float:
    """Return the fraction of keywords present in the normalized answer."""
    normalized_answer = normalize_text(answer).casefold()
    normalized_keywords = [normalize_text(keyword).casefold() for keyword in keywords]
    if not normalized_keywords:
        return 1.0
    return sum(keyword in normalized_answer for keyword in normalized_keywords) / len(normalized_keywords)
