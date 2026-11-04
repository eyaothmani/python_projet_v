"""Split sections into chunks small enough for the embedding model, keeping all metadata.

Short sections become a single chunk; long ones are split on paragraphs/lines with a small overlap.
Each chunk gets a stable ID ("<section_id>::<n>") and a content hash, used to update the index
without duplicates.
"""
import hashlib
from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.config import CHUNK_OVERLAP, CHUNK_SIZE
from src.ingestion.section import Section


@dataclass
class Chunk:
    """A piece of a section, ready to be embedded and stored."""

    chunk_id: str
    text: str  # text that is embedded: a short header + the chunk content
    metadata: dict  # flat values only (str/int), as required by the vector store


def make_header(section: Section) -> str:
    """Context line added before each chunk so the embedding knows version and location."""
    return f"Python {section.version} | {' > '.join(section.heading_path)}"


def chunk_metadata(section: Section, n: int, text: str) -> dict:
    """Metadata stored with chunk n of a section."""
    return {
        "chunk_id": f"{section.section_id}::{n}", "section_id": section.section_id, "version": section.version,
        "doc_type": section.doc_type, "module": section.module, "doc_path": section.doc_path,
        "title": section.title, "heading_path": " > ".join(section.heading_path),
        "source_url": section.source_url, "chunk_index": n,
        "content_hash": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }


def chunk_section(section: Section, splitter: RecursiveCharacterTextSplitter) -> list[Chunk]:
    """Split one section into chunks that inherit the section metadata."""
    texts = [f"{make_header(section)}\n\n{part}" for part in splitter.split_text(section.text)]
    return [Chunk(f"{section.section_id}::{n}", text, chunk_metadata(section, n, text)) for n, text in enumerate(texts)]


def chunk_sections(sections: list[Section]) -> list[Chunk]:
    """Chunk every section of a version."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP, separators=["\n\n", "\n", " ", ""]
    )
    return [chunk for section in sections for chunk in chunk_section(section, splitter)]
