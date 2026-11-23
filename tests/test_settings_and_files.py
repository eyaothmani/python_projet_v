"""Tests of the LLM settings (.env) and of the ingestion files: archive link and sections JSONL."""
import io
import json

import pytest

from src import llm
from src.ingestion import archive, sections_io
from tests.test_parse import SAMPLE


@pytest.fixture
def no_settings(monkeypatch):
    """No LLM setting at all: the developer's own .env must not leak into the test."""
    monkeypatch.setenv("ENV_FILE", "missing.env")
    for name in ("LLM_PROVIDER", "LLM_MODEL", "LLM_API_KEY", "LLM_BASE_URL"):
        monkeypatch.delenv(name, raising=False)


def test_each_missing_or_wrong_llm_setting_is_named(no_settings, monkeypatch):
    with pytest.raises(RuntimeError, match="LLM_MODEL is not set"):
        llm.get_llm()
    monkeypatch.setenv("LLM_MODEL", "some-model")
    with pytest.raises(RuntimeError, match="LLM_API_KEY is not set"):
        llm.get_llm()
    monkeypatch.setenv("LLM_PROVIDER", "other")
    with pytest.raises(RuntimeError, match="Unknown LLM_PROVIDER"):
        llm.get_llm()


def test_an_openai_compatible_api_is_configured_from_the_settings(no_settings, monkeypatch):
    for name, value in {"LLM_MODEL": "some-model", "LLM_API_KEY": "test-key", "LLM_BASE_URL": "http://127.0.0.1:9/v1"}.items():
        monkeypatch.setenv(name, value)
    model = llm.get_llm()  # no network call: the client is only created
    assert (model.model_name, model.temperature, model.openai_api_base) == ("some-model", 0.0, "http://127.0.0.1:9/v1")


def test_the_archive_link_is_read_from_the_download_page(monkeypatch):
    pages = iter([b'<a href="archives/python-3.12.7-docs-text.zip">Plain text</a>', b"<html>no link</html>"])
    monkeypatch.setattr(archive.urllib.request, "urlopen", lambda url, timeout: io.BytesIO(next(pages)))
    url = archive.find_archive_url("3.12")
    assert url == "https://docs.python.org/3.12/archives/python-3.12.7-docs-text.zip"
    with pytest.raises(RuntimeError, match="download the zip manually"):
        archive.find_archive_url("3.12")


def test_pages_are_parsed_and_saved_as_jsonl(tmp_path, monkeypatch):
    page = tmp_path / "raw" / "3.12" / "docs" / "library" / "demo.txt"
    page.parent.mkdir(parents=True)
    page.write_text(SAMPLE, encoding="utf-8")
    monkeypatch.setattr(sections_io, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(sections_io, "PROCESSED_DIR", tmp_path / "processed")
    sections = sections_io.parse_version("3.12")
    out = sections_io.save_sections(sections, "3.12")
    saved = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines()]
    assert [s["section_id"] for s in saved] == [s.section_id for s in sections]
    assert saved[0]["section_id"].startswith("3.12/library/demo#") and saved[0]["module"] == "demo"
