"""Context sent to the LLM: the retrieved sections, the best ones with their neighbouring chunks.

A detail cut at a chunk boundary is not lost: the chunks just before and after the retrieved one are merged.
"""
from langchain_chroma import Chroma
from langchain_core.documents import Document

from src.retrieval.retriever import retrieve
from src.retrieval.vector import get_store

NEIGHBOR_SECTIONS = 2  # number of top sections that get their neighbouring chunks


def add_neighbor_chunks(docs: list[Document], store: Chroma, top_sections: int = NEIGHBOR_SECTIONS) -> list[Document]:
    """Merge the chunks just before and after the retrieved one, for the `top_sections` best sections."""
    expanded = []
    for position, doc in enumerate(docs):
        if position >= top_sections:
            expanded.append(doc)
            continue
        section_id, n = doc.metadata["section_id"], doc.metadata["chunk_index"]
        neighbors = store.get(ids=[f"{section_id}::{i}" for i in (n - 1, n + 1) if i >= 0],
                              include=["documents", "metadatas"])
        texts = {m["chunk_index"]: t for t, m in zip(neighbors["documents"], neighbors["metadatas"])}
        texts[n] = doc.page_content
        header = doc.page_content.split("\n\n", 1)[0]  # "Python 3.12 | Section > Subsection"
        bodies = [texts[i].split("\n\n", 1)[-1] for i in sorted(texts)]
        expanded.append(Document(page_content=header + "\n\n" + "\n\n".join(bodies), metadata=doc.metadata))
    return expanded


def retrieve_with_context(query: str, version: str, k: int = 5) -> list[Document]:
    """Retrieval used by the assistant: top k sections, the best ones with their neighbouring chunks."""
    return add_neighbor_chunks(retrieve(query, version, k), get_store())
