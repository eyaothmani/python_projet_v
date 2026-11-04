"""Keep the Chroma collection in sync with the docs, without duplicates.

Update strategy (per version), based on stable chunk IDs and content hashes:
- chunk ID unknown              -> added
- chunk ID known, hash changed  -> updated (upsert replaces the old vector)
- chunk ID known, same hash     -> unchanged (not re-embedded)
- chunk ID no longer produced   -> deleted
"""
from langchain_chroma import Chroma

from src.ingestion.chunk import Chunk

BATCH_SIZE = 128


def index_version(store: Chroma, chunks: list[Chunk], version: str) -> dict[str, int]:
    """Synchronize the stored chunks of one version with `chunks`; return what changed."""
    existing = store.get(where={"version": version}, include=["metadatas"])
    old_hashes = {cid: meta["content_hash"] for cid, meta in zip(existing["ids"], existing["metadatas"])}
    new_ids = {chunk.chunk_id for chunk in chunks}

    to_delete = [cid for cid in old_hashes if cid not in new_ids]
    to_upsert = [c for c in chunks if old_hashes.get(c.chunk_id) != c.metadata["content_hash"]]

    if to_delete:
        store.delete(ids=to_delete)
    for start in range(0, len(to_upsert), BATCH_SIZE):
        batch = to_upsert[start : start + BATCH_SIZE]
        store.add_texts(texts=[c.text for c in batch], metadatas=[c.metadata for c in batch],
                        ids=[c.chunk_id for c in batch])
        print(f"[{version}] embedded {start + len(batch)}/{len(to_upsert)} chunks", flush=True)

    updated = sum(1 for c in to_upsert if c.chunk_id in old_hashes)
    return {"added": len(to_upsert) - updated, "updated": updated,
            "deleted": len(to_delete), "unchanged": len(chunks) - len(to_upsert)}
