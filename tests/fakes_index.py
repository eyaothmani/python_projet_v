"""Test doubles for ingestion and retrieval: sections and indexes built with fake embeddings (no download)."""
from langchain_chroma import Chroma
from langchain_core.embeddings import DeterministicFakeEmbedding

from src.ingestion.chunk import chunk_sections
from src.ingestion.index import index_version
from src.ingestion.keyword_index import sync_keyword_index
from src.ingestion.section import Section
from src.ingestion.store import get_vector_store

LONG_TEXT = "\n\n".join(f"Paragraph {i}. " + "word " * 60 for i in range(40))


def make_section(name: str, text: str, version: str = "3.12") -> Section:
    """A section of the fake page library/demo."""
    return Section(
        section_id=f"{version}/library/demo#{name}", version=version, doc_type="library",
        module="demo", doc_path="library/demo", title=name, heading_path=["demo", name],
        level=2, text=text, source_url=f"https://docs.python.org/{version}/library/demo.html",
    )


def fake_store(tmp_path) -> Chroma:
    """An empty Chroma collection in a temporary folder."""
    return get_vector_store(tmp_path, embeddings=DeterministicFakeEmbedding(size=32), collection_name="test")


def build_indexes(tmp_path, sections_by_version: dict) -> tuple:
    """Vector store + keyword index in a temporary folder, filled with the given sections."""
    store, keyword_db = fake_store(tmp_path), tmp_path / "keywords.sqlite"
    for version, sections in sections_by_version.items():
        chunks = chunk_sections(sections)
        index_version(store, chunks, version)
        sync_keyword_index(chunks, version, keyword_db)
    return store, keyword_db
