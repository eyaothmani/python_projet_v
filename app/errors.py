"""What the page says when a question fails."""
import logging

from src.validation import QuestionError

LOGGER = logging.getLogger("versiondocs")


def failure_message(error: Exception) -> str:
    """A short message for the page. The full error only goes to the server log: provider errors can
    contain internal details (URLs, request ids, account limits)."""
    if isinstance(error, QuestionError):  # our own input checks: written for the user
        return str(error)
    LOGGER.error("The question failed", exc_info=error)
    if type(error).__name__ == "RateLimitError":
        return "The LLM provider refused the request (rate limit or quota used up). Wait a little and try again."
    return "The assistant failed (LLM provider or network problem). The details are in the server log."
