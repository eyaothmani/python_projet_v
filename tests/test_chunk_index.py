"""Tests for chunking and for re-indexing without duplicates (fake embeddings, no model download)."""
from dataclasses import replace

from src.config import CHUNK_SIZE
from src.ingestion.chunk import chunk_sections
from src.ingestion.index import index_version
from tests.fakes_index import LONG_TEXT, fake_store, make_section


def test_short_section_is_one_chunk_with_metadata():
    chunks = chunk_sections([make_section("intro", "Short text.")])
    assert len(chunks) == 1
    chunk = chunks[0]
    assert chunk.chunk_id == "3.12/library/demo#intro::0"
    assert chunk.text.startswith("Python 3.12 | demo > intro")
    assert chunk.metadata["version"] == "3.12"
    assert chunk.metadata["heading_path"] == "demo > intro"


def test_long_section_is_split_under_the_size_limit():
    chunks = chunk_sections([make_section("long", LONG_TEXT)])
    assert len(chunks) > 1
    assert [c.metadata["chunk_index"] for c in chunks] == list(range(len(chunks)))
    header_len = len("Python 3.12 | demo > long\n\n")
    assert all(len(c.text) <= CHUNK_SIZE + header_len for c in chunks)


def test_reindexing_updates_without_duplicates(tmp_path):
    store = fake_store(tmp_path)
    sections = [make_section("a", "Alpha."), make_section("b", "Beta."), make_section("c", "Gamma.")]
    assert index_version(store, chunk_sections(sections), "3.12")["added"] == 3
    index_version(store, chunk_sections([make_section("a", "Alpha.", version="3.11")]), "3.11")

    # same content again: nothing re-embedded, nothing duplicated
    assert index_version(store, chunk_sections(sections), "3.12") == {
        "added": 0, "updated": 0, "deleted": 0, "unchanged": 3}

    # "b" changed, "c" removed, "d" new
    new_sections = [sections[0], replace(sections[1], text="Beta v2."), make_section("d", "Delta.")]
    assert index_version(store, chunk_sections(new_sections), "3.12") == {
        "added": 1, "updated": 1, "deleted": 1, "unchanged": 1}

    stored = store.get(where={"version": "3.12"})
    assert sorted(stored["ids"]) == sorted(c.chunk_id for c in chunk_sections(new_sections))
    assert "Python 3.12 | demo > b\n\nBeta v2." in stored["documents"]
    assert len(store.get(where={"version": "3.11"})["ids"]) == 1  # the other version was not touched
