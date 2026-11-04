"""Tests of the reading of LLM answers: citations, look-alike characters and inline reasoning."""
from src.graph.citations import is_cited, strip_reasoning


def test_citation_detection_accepts_shortened_titles():
    meta = {"version": "3.12", "module": "whatsnew", "title": "PEP 701: Syntactic formalization of f-strings"}
    assert is_cited(meta, "New syntax [3.12 | whatsnew | PEP 701: Syntactic formalization of f-strings].")
    assert is_cited(meta, "New syntax [3.12 | whatsnew | PEP 701].")
    assert is_cited(meta, "New syntax [3.12 | whatsnew | PEP 701].")  # narrow no-break space
    assert is_cited(meta, "[3.12 | whatsnew | PEP 701: Syntactic formalization of f‑strings]")  # U+2011
    assert not is_cited(meta, "New syntax [3.11 | whatsnew | PEP 701].")  # wrong version
    assert not is_cited(meta, "New syntax [3.12 | whatsnew | distutils].")  # other section


def test_inline_reasoning_is_removed():
    assert strip_reasoning("<thought>maybe [3.11 | re | Functions]</thought>Final [3.11 | json | Exceptions].") \
        == "Final [3.11 | json | Exceptions]."
    assert strip_reasoning("<think>draft</think>\nAnswer.") == "Answer."
    assert strip_reasoning("cut draft</thought>Answer.") == "Answer."  # opening tag missing
    assert strip_reasoning("Plain answer.") == "Plain answer."
