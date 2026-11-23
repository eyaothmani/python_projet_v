"""The persistent Chroma collection and its local embedding model."""
from pathlib import Path

import torch
from langchain_chroma import Chroma
from langchain_core.embeddings import Embeddings
from langchain_huggingface import HuggingFaceEmbeddings

from src.config import CHROMA_DIR, COLLECTION_NAME, EMBEDDING_MODEL, EMBEDDING_THREADS


def get_embeddings() -> HuggingFaceEmbeddings:
    """Local sentence-transformers model; normalized vectors so cosine = dot product.

    The model is read from the local cache first, so the app starts without internet (no call to the
    Hugging Face Hub); it is downloaded only when it is not cached yet (first run)."""
    torch.set_num_threads(EMBEDDING_THREADS)
    options = {"model_name": EMBEDDING_MODEL, "encode_kwargs": {"normalize_embeddings": True}}
    try:
        return HuggingFaceEmbeddings(model_kwargs={"local_files_only": True}, **options)
    except OSError:  # not cached yet
        return HuggingFaceEmbeddings(**options)


def get_vector_store(persist_dir: Path = CHROMA_DIR, embeddings: Embeddings | None = None,
                     collection_name: str = COLLECTION_NAME) -> Chroma:
    """Open (or create) the persistent Chroma collection."""
    return Chroma(
        collection_name=collection_name,
        embedding_function=embeddings or get_embeddings(),
        persist_directory=str(persist_dir),
        collection_metadata={"hnsw:space": "cosine"},
    )
