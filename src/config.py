"""Central configuration: paths, documentation versions and the subset of pages we index."""
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
CHROMA_DIR = ROOT_DIR / "chroma_db"
KEYWORD_INDEX_PATH = ROOT_DIR / "data" / "keyword_index.sqlite"  # BM25 index (SQLite FTS5)

# Chunking: sections longer than CHUNK_SIZE characters are split with a small overlap.
CHUNK_SIZE = 1500
CHUNK_OVERLAP = 150

# Local embedding model (no API key needed) and vector store collection.
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
EMBEDDING_THREADS = 4  # CPU threads used for embeddings, to keep the laptop responsive
COLLECTION_NAME = "python_docs"

# Retrieval: "hybrid" (vector + BM25, default) or "vector" (baseline). See src/retrieval/retriever.py.
RETRIEVAL_MODE = "hybrid"

# Longest question accepted (web interface, CLI and MCP tools): a longer text only costs LLM quota.
MAX_QUESTION_CHARS = 2000

# Documentation versions supported by the assistant.
VERSIONS = ["3.11", "3.12"]

DOCS_BASE_URL = "https://docs.python.org"

# Pages kept from each archive, as paths relative to the archive root (without ".txt").
# "tutorial/*" keeps every tutorial page. Missing pages (e.g. whatsnew/3.12 in 3.11) are skipped.
LIBRARY_PAGES = [
    "os", "pathlib", "asyncio", "asyncio-task", "asyncio-runner", "typing", "json", "re",
    "datetime", "collections", "itertools", "subprocess", "logging", "argparse",
]
DOC_SUBSET = (
    ["tutorial/*"]
    + [f"library/{page}" for page in LIBRARY_PAGES]
    + ["whatsnew/3.11", "whatsnew/3.12"]
)
