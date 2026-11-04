"""Reciprocal Rank Fusion (RRF) of several rankings, at section level.

score(section) = sum over rankings of 1 / (RRF_K + rank). Each section counts once per ranking, so a long
section split into many chunks gets no unfair bonus; the chunk kept is the best-ranked one.
"""
from langchain_core.documents import Document

RRF_K = 60  # standard RRF constant


def fuse_rankings(rankings: list[list[Document]], k: int) -> list[Document]:
    """Fuse rankings of chunks into the k best sections (with "score" = RRF score in their metadata)."""
    scores: dict[str, float] = {}
    best_chunk: dict[str, tuple[int, Document]] = {}  # section_id -> (best rank, chunk)
    for ranking in rankings:
        seen: list[str] = []
        for doc in ranking:
            section_id = doc.metadata["section_id"]
            if section_id in seen:
                continue
            seen.append(section_id)
            rank = len(seen)
            if section_id not in best_chunk or rank < best_chunk[section_id][0]:
                best_chunk[section_id] = (rank, doc)
            scores[section_id] = scores.get(section_id, 0.0) + 1 / (RRF_K + rank)
    docs = []
    for section_id in sorted(scores, key=lambda s: -scores[s])[:k]:
        chunk = best_chunk[section_id][1]
        doc = Document(page_content=chunk.page_content, metadata=dict(chunk.metadata))
        doc.metadata["score"] = round(scores[section_id], 4)
        docs.append(doc)
    return docs
