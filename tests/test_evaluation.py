"""Tests of the benchmark: checks of the evaluation set, retrieval scores, generation scores and resumable runs."""
from langchain_core.documents import Document

from src.evaluation.generation_run import run_generation
from src.evaluation.questions import Question, check_questions, load_questions
from src.evaluation.report import markdown_table, summarize
from src.evaluation.retrieval_eval import evaluate_retrieval

LOOKUP = Question("L1", "lookup", "3.12", "How to batch?", "search", ["3.12/library/itertools#f"], ["batched"])
OUT = Question("O1", "out_of_scope", "3.12", "TensorFlow?", None, [], [])
STATE = {"answer": "Use batched [3.12 | itertools | f].", "versions": ["3.12"], "intent": "search", "attempts": 1,
         "sources": [{"section_id": "3.12/library/itertools#f", "cited": True}]}


def test_the_repository_set_has_60_questions_of_the_five_types():
    questions = load_questions()
    assert len(questions) == 60 and len({q.id for q in questions}) == 60
    assert [sum(q.type == t for q in questions) for t in ("lookup", "version_specific", "comparison",
                                                          "troubleshooting", "out_of_scope")] == [22, 14, 10, 10, 4]


def test_the_set_is_refused_when_a_section_or_a_keyword_is_wrong():
    assert check_questions([LOOKUP, OUT], {"3.12/library/itertools#f": "itertools.batched(iterable, n)"}) == []
    problems = check_questions([LOOKUP], {"3.12/library/itertools#f": "nothing here"})
    assert problems == ["L1: keyword 'batched' is in none of its expected sections"]
    assert "does not exist" in check_questions([LOOKUP], {})[0]


def test_retrieval_scores_use_distinct_sections():
    def search(query, version, k, mode):
        ids = ["3.12/library/x#a", "3.12/library/x#a", "3.12/library/itertools#f"]  # two chunks of one section
        return [Document(page_content="", metadata={"section_id": i, "version": version}) for i in ids]

    [row] = evaluate_retrieval([LOOKUP, OUT], "hybrid", search)  # out-of-scope questions are skipped
    assert (row["recall@1"], row["recall@3"], row["mrr"], row["wrong_version_chunks"]) == (0.0, 1.0, 0.5, 0)


def test_generation_run_scores_saves_and_resumes(tmp_path):
    asked = []

    def ask_fn(question):
        asked.append(question.id)
        refusal = {**STATE, "answer": "I don't know based on the Python 3.12 documentation.", "sources": []}
        return refusal if question is OUT else STATE

    rows = run_generation([LOOKUP, OUT], ask_fn, tmp_path / "rows.jsonl")
    assert rows[0]["cites_expected"] == 1.0 and rows[0]["keyword_coverage"] == 1.0 and rows[1]["correct_refusal"] == 1.0
    assert len(run_generation([LOOKUP, OUT], ask_fn, tmp_path / "rows.jsonl", resume=True)) == 2
    assert asked == ["L1", "O1"]  # the resumed run asked nothing again
    table = summarize(rows, ["cites_expected", "correct_refusal"])
    assert "| ALL | 2 | 1.0 | 1.0 |" in markdown_table(table)


def test_a_daily_quota_stops_the_run_and_keeps_the_rows(tmp_path):
    def ask_fn(question):
        if question is OUT:
            raise RuntimeError("Error code: 429 - Rate limit reached on tokens per day (TPD)")
        return STATE

    assert [row["id"] for row in run_generation([LOOKUP, OUT], ask_fn, tmp_path / "rows.jsonl")] == ["L1"]
