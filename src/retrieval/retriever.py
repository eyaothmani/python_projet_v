"""Version-filtered retrieval: vector search (baseline) or hybrid vector + BM25 search.

Core rule of the project: a query is only ever matched against chunks of ONE version,
so answers never mix Python 3.11 and 3.12.
- vector search (Chroma) finds passages with the same meaning;
- BM25 keyword search (SQLite FTS5) finds exact names such as "json.loads" that embeddings can miss;
- the two rankings are fused with RRF (fusion.py).
"""
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document

from src.config import KEYWORD_INDEX_PATH, RETRIEVAL_MODE, VERSIONS
from src.ingestion.keyword_index import keyword_search
from src.retrieval.fusion import fuse_rankings
from src.retrieval.vector import QUERY_PREFIX, get_store, vector_search

CANDIDATES = 20  # chunks taken from each ranking before fusion


def retrieve(query: str, version: str, k: int = 5, store: Chroma | None = None,
             mode: str = RETRIEVAL_MODE, keyword_db: Path = KEYWORD_INDEX_PATH) -> list[Document]:
    """Return the k most relevant chunks of `version`, best first, with a "score" in their metadata.

    mode="vector": plain semantic search (baseline). mode="hybrid": vector + BM25 fused with RRF.
    """
    if version not in VERSIONS:
        raise ValueError(f"Unknown version {version!r}, expected one of {VERSIONS}")
    store = store or get_store()
    if mode == "vector":
        return vector_search(store, query, version, k)
    if mode == "hybrid":
        rankings = [
            vector_search(store, query, version, CANDIDATES, prefix=QUERY_PREFIX),
            keyword_search(query, version, CANDIDATES, keyword_db),
        ]
        return fuse_rankings(rankings, k)
    raise ValueError(f"Unknown retrieval mode {mode!r}: use 'vector' or 'hybrid'.")
