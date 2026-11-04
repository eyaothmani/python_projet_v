"""Tests of the version filter in both retrieval modes and of the neighbour chunks."""
from langchain_core.documents import Document

from src.retrieval.context import add_neighbor_chunks
from src.retrieval.retriever import retrieve
from tests.fakes_index import LONG_TEXT, build_indexes, make_section


def test_retrieve_never_mixes_versions(tmp_path):
    sections = {v: [make_section(name, f"{name} explained with json.loads", version=v)
                    for name in ["alpha", "beta", "gamma"]] for v in ["3.11", "3.12"]}
    store, keyword_db = build_indexes(tmp_path, sections)
    for mode in ["vector", "hybrid"]:
        docs = retrieve("json.loads", "3.11", k=3, store=store, mode=mode, keyword_db=keyword_db)
        assert docs and all(d.metadata["version"] == "3.11" for d in docs)


def test_neighbor_chunks_are_merged_in_order(tmp_path):
    store, _ = build_indexes(tmp_path, {"3.12": [make_section("long", LONG_TEXT)]})
    middle = store.get(ids=["3.12/library/demo#long::2"], include=["documents", "metadatas"])
    retrieved = [Document(page_content=middle["documents"][0], metadata=middle["metadatas"][0])]
    merged = add_neighbor_chunks(retrieved, store)[0].page_content
    assert merged.startswith("Python 3.12 | demo > long\n\n")
    assert merged.count("Python 3.12 | demo > long") == 1  # header kept once
    assert len(merged) > 2 * len(retrieved[0].page_content)  # chunks 1, 2 and 3
