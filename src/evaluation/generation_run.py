"""Running the answer-generation benchmark: one question after the other, resumable, stopped by a daily quota."""
import time
from pathlib import Path
from typing import Callable

from src.evaluation.generation_eval import score_answer
from src.evaluation.questions import Question
from src.evaluation.report import append_jsonl, read_jsonl


def is_daily_quota_error(error: Exception) -> bool:
    """Return whether an exception reports a daily quota limit rather than a transient limit."""
    message = str(error).casefold()
    daily_markers = (
        "tokens per day",
        "requests per day",
        "perday",
        "daily quota",
        "daily limit",
        "tpd",
    )
    return any(marker in message for marker in daily_markers)


def run_generation(questions: list[Question], ask_fn: Callable[[Question], dict], rows_path: Path,
                   resume: bool = False) -> list[dict]:
    """Score every question; each row is saved at once, so `resume` skips the questions already done.
    A daily quota error stops the run (resume it the next day); other errors stop it too."""
    rows = read_jsonl(rows_path) if resume else []
    if not resume and rows_path.exists():
        rows_path.unlink()
    done = {row["id"] for row in rows}
    for question in questions:
        if question.id in done:
            continue
        start = time.perf_counter()
        try:
            state = ask_fn(question)
        except Exception as error:
            if is_daily_quota_error(error):
                print(f"Daily LLM quota reached at {question.id}: run again later with --resume.")
                break
            raise
        row = score_answer(question, state, time.perf_counter() - start)
        append_jsonl(row, rows_path)
        rows.append(row)
        print(f"{question.id} {row['seconds']:>5} s  {row['answer'][:70]!r}")
    return rows
