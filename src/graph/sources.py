"""Retrieved chunks as LLM context, and as the list of sources returned with the answer."""
from langchain_core.documents import Document

from src.graph.citations import is_cited


def citation_label(meta: dict) -> str:
    """Label the LLM must use to cite a chunk: [version | module | section]."""
    return f"[{meta['version']} | {meta['module']} | {meta['title']}]"


def build_context(docs: list[Document]) -> str:
    """Format the retrieved chunks with their citation labels."""
    return "\n\n---\n\n".join(f"{citation_label(d.metadata)}\n{d.page_content}" for d in docs)


def list_sources(docs: list[Document], answer: str) -> list[dict]:
    """One source per section, cited ones first; `cited` tells if the answer uses its label."""
    sources, seen = [], set()
    for doc in docs:
        meta = doc.metadata
        if meta["section_id"] in seen:
            continue
        seen.add(meta["section_id"])
        sources.append({
            "label": citation_label(meta),
            "version": meta["version"],
            "module": meta["module"],
            "section": meta["heading_path"],
            "url": meta["source_url"],
            "section_id": meta["section_id"],
            "cited": is_cited(meta, answer),
        })
    return sorted(sources, key=lambda s: not s["cited"])  # stable sort keeps retrieval order
