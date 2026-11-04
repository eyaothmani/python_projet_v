"""Persistent keyword index (BM25) in SQLite FTS5, built at ingestion time next to the vector store.

FTS5 is built into Python's sqlite3: an inverted index on disk with BM25 ranking, so nothing has to be
rebuilt in memory when the assistant starts, and it scales to millions of chunks.
"""
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from langchain_core.documents import Document

from src.config import KEYWORD_INDEX_PATH
from src.ingestion.chunk import Chunk

# "tokenchars '_'" keeps names such as capture_output as one token.
SCHEMA = (
    "CREATE VIRTUAL TABLE IF NOT EXISTS chunks USING fts5("
    "chunk_id UNINDEXED, version UNINDEXED, metadata UNINDEXED, text, "
    "tokenize=\"unicode61 tokenchars '_'\")"
)


def connect(db_path: Path) -> sqlite3.Connection:
    """Open the index database, creating the table if needed."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute(SCHEMA)
    return conn


def sync_keyword_index(chunks: list[Chunk], version: str, db_path: Path = KEYWORD_INDEX_PATH) -> int:
    """Replace the rows of `version` with `chunks` (no embeddings involved: a full rewrite takes milliseconds)."""
    with closing(connect(db_path)) as conn, conn:
        conn.execute("DELETE FROM chunks WHERE version = ?", (version,))
        conn.executemany(
            "INSERT INTO chunks (chunk_id, version, metadata, text) VALUES (?, ?, ?, ?)",
            [(c.chunk_id, version, json.dumps(c.metadata), c.text) for c in chunks],
        )
    return len(chunks)


def keyword_search(query: str, version: str, k: int, db_path: Path = KEYWORD_INDEX_PATH) -> list[Document]:
    """BM25 search restricted to one version; any query word may match (OR), rarer words weigh more."""
    words = dict.fromkeys(re.findall(r"[a-z0-9_]+", query.lower()))
    if not words:
        return []
    match = " OR ".join(f'"{word}"' for word in words)
    with closing(connect(db_path)) as conn:
        rows = conn.execute(
            "SELECT text, metadata FROM chunks WHERE chunks MATCH ? AND version = ? ORDER BY bm25(chunks) LIMIT ?",
            (match, version, k),
        ).fetchall()
    return [Document(page_content=text, metadata=json.loads(metadata)) for text, metadata in rows]
