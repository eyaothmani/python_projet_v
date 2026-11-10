"""Tests for the benchmark helpers."""
from src.evaluation.generation_run import is_daily_quota_error


def test_daily_quota_stops_the_run_but_not_other_errors():
    assert is_daily_quota_error(Exception("Error code: 429 - Rate limit ... on tokens per day (TPD)"))
    assert is_daily_quota_error(Exception("429 Quota exceeded, limit: GenerateRequestsPerDayPerProjectPerModel"))
    assert not is_daily_quota_error(Exception("Error code: 429 - Rate limit ... on tokens per minute (TPM)"))
    assert not is_daily_quota_error(Exception("Request timed out"))
