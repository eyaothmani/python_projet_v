"""Tests for the retrieval and generation evaluation metrics."""
from src.evaluation.metrics import (
    cited_versions,
    is_refusal,
    keyword_coverage,
    recall_at_k,
    reciprocal_rank,
)

RETRIEVED = ["a", "b", "c", "d", "e"]


def test_recall_at_k():
    assert recall_at_k(RETRIEVED, {"c"}, k=1) == 0.0
    assert recall_at_k(RETRIEVED, {"c"}, k=3) == 1.0
    assert recall_at_k(RETRIEVED, {"z"}, k=5) == 0.0
    assert recall_at_k(RETRIEVED, {"z", "b"}, k=3) == 1.0  # one expected section is enough


def test_reciprocal_rank():
    assert reciprocal_rank(RETRIEVED, {"a"}) == 1.0
    assert reciprocal_rank(RETRIEVED, {"d", "b"}) == 0.5  # first relevant is at rank 2
    assert reciprocal_rank(RETRIEVED, {"z"}) == 0.0


def test_keyword_coverage():
    assert keyword_coverage("Use itertools.batched()", ["batched"]) == 1.0
    assert keyword_coverage("Use dumps()", ["dumps", "indent"]) == 0.5
    assert keyword_coverage("anything", []) == 1.0
    assert keyword_coverage("See PEP 701", ["PEP 701"]) == 1.0  # special space normalized


def test_is_refusal():
    assert is_refusal("I don't know based on the Python 3.12 documentation.")
    assert is_refusal('"I don\'t know based on the Python 3.11 documentation."')
    assert not is_refusal("Use asyncio.timeout() [3.11 | asyncio | Timeouts].")


def test_cited_versions():
    answer = "A [3.11 | asyncio | Timeouts] and B [3.12 | whatsnew | PEP 701]."
    assert cited_versions(answer) == ["3.11", "3.12"]
