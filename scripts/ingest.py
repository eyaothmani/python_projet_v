"""Ingestion entry point: download, parse, chunk and index the docs of each version.

Usage: python -m scripts.ingest [--versions 3.11 3.12] [--force-download]
Running it again only re-embeds chunks that changed (see src/ingestion/index.py); the keyword (BM25)
index is rewritten for each version (see src/ingestion/keyword_index.py).
"""
import argparse
from collections import Counter

from src.config import VERSIONS
from src.ingestion.chunk import chunk_sections
from src.ingestion.download import download_version
from src.ingestion.index import index_version
from src.ingestion.keyword_index import sync_keyword_index
from src.ingestion.sections_io import parse_version, save_sections
from src.ingestion.store import get_vector_store


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--versions", nargs="+", default=VERSIONS, choices=VERSIONS)
    parser.add_argument("--force-download", action="store_true", help="re-download the archives")
    args = parser.parse_args()

    store = get_vector_store()
    for version in args.versions:
        pages = download_version(version, force=args.force_download)
        sections = parse_version(version)
        save_sections(sections, version)
        chunks = chunk_sections(sections)
        stats = index_version(store, chunks, version)
        keyword_rows = sync_keyword_index(chunks, version)
        per_type = Counter(s.doc_type for s in sections)
        print(f"[{version}] {len(pages)} pages -> {len(sections)} sections {dict(per_type)} -> {len(chunks)} chunks")
        print(f"[{version}] vector index: {stats} | keyword index: {keyword_rows} chunks")


if __name__ == "__main__":
    main()
