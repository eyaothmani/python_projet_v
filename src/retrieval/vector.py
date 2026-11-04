"""Vector store access and semantic search restricted to one version."""
from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.documents import Document

from src.ingestion.store import get_vector_store

# Instruction recommended by BAAI for bge-*-v1.5 retrieval queries (passages are embedded without it).
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


@lru_cache(maxsize=1)
def get_store() -> Chroma:
    """Open the vector store once (loading the embedding model takes a few seconds)."""
    return get_vector_store()


def vector_search(store: Chroma, query: str, version: str, k: int, prefix: str = "") -> list[Document]:
    """Semantic search restricted to one version; the similarity is stored as metadata["score"]."""
    embedding = store.embeddings.embed_query(prefix + query)
    results = store.similarity_search_by_vector_with_relevance_scores(embedding, k=k, filter={"version": version})
    for doc, score in results:
        doc.metadata["score"] = round(score, 4)
    return [doc for doc, _ in results]
