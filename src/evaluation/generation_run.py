"""Helpers for running answer-generation evaluations."""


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
