"""Tests of the persistent BM25 index (SQLite FTS5)."""
from src.ingestion.chunk import chunk_sections
from src.ingestion.keyword_index import keyword_search, sync_keyword_index
from tests.fakes_index import build_indexes, make_section


def test_keyword_index_ranks_exact_names_and_filters_versions(tmp_path):
    sections = {v: [make_section("run", "Use capture_output=True to keep the output.", version=v),
                    make_section("other", "Something unrelated about dates.", version=v)]
                for v in ["3.11", "3.12"]}
    _, keyword_db = build_indexes(tmp_path, sections)
    results = keyword_search("how to use capture_output?", "3.12", k=5, db_path=keyword_db)
    assert results[0].metadata["section_id"] == "3.12/library/demo#run"
    assert all(d.metadata["version"] == "3.12" for d in results)


def test_keyword_index_sync_replaces_old_rows(tmp_path):
    keyword_db = tmp_path / "keywords.sqlite"
    sync_keyword_index(chunk_sections([make_section("a", "alpha text")]), "3.12", keyword_db)
    sync_keyword_index(chunk_sections([make_section("b", "beta text")]), "3.12", keyword_db)
    found = keyword_search("text", "3.12", k=10, db_path=keyword_db)
    assert [d.metadata["section_id"] for d in found] == ["3.12/library/demo#b"]  # no duplicate, no stale row
