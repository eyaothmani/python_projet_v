"""Tests of the Reciprocal Rank Fusion at section level."""
from langchain_core.documents import Document

from src.retrieval.fusion import fuse_rankings


def doc(section_id: str, n: int = 0) -> Document:
    return Document(page_content=f"{section_id} chunk {n}", metadata={"section_id": section_id})


def test_fusion_counts_each_section_once_per_ranking():
    # "big" has 3 chunks at the top of the vector ranking but must not beat "exact",
    # which is ranked well by both searches.
    vector = [doc("big", 0), doc("big", 1), doc("exact"), doc("big", 2)]
    keyword = [doc("exact"), doc("other")]
    fused = fuse_rankings([vector, keyword], k=3)
    assert [d.metadata["section_id"] for d in fused] == ["exact", "big", "other"]
    assert fused[0].metadata["score"] > fused[1].metadata["score"]


def test_fusion_keeps_the_best_ranked_chunk_of_each_section():
    # "json" chunk 0 is far down the vector ranking, chunk 2 is first in the keyword ranking
    vector = [doc("a"), doc("b"), doc("c"), doc("json", 0)]
    keyword = [doc("json", 2), doc("a")]
    fused = {d.metadata["section_id"]: d.page_content for d in fuse_rankings([vector, keyword], k=4)}
    assert fused["json"] == "json chunk 2"
