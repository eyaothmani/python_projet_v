"""Checks of the user's text before it reaches the retriever or the LLM (web interface, CLI and MCP tools)."""
from src.config import MAX_QUESTION_CHARS


class QuestionError(ValueError):
    """The question cannot be used as written; the message is written for the user."""


def check_question(text: str) -> None:
    """Refuse an empty question and a text longer than MAX_QUESTION_CHARS."""
    if not text.strip():
        raise QuestionError("The question is empty.")
    if len(text) > MAX_QUESTION_CHARS:
        raise QuestionError(f"The question is too long ({len(text)} characters, at most {MAX_QUESTION_CHARS}).")
