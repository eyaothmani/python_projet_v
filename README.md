# Versioned Technical Documentation Assistant

A RAG assistant that answers questions about the **Python 3.11** and **Python 3.12** documentation,
always from the **correct version**, with citations. End-of-course project, *AI Engineering* module.

## Quickstart (5 commands)

```bash
python -m venv .venv && .venv\Scripts\activate          # Linux/macOS: source .venv/bin/activate
pip install torch --index-url https://download.pytorch.org/whl/cpu && pip install -r requirements.txt
python -m scripts.ingest                                 # download + index (~15-20 min on CPU the first time)
python -m streamlit run app/streamlit_app.py             # web UI on http://localhost:8501 (needs .env)
python -m scripts.run_eval                               # retrieval benchmark, no LLM key needed
```

Other entry points: `python -m scripts.ask "question" --version 3.12` (command line),
`python -m scripts.demo_mcp_client` (MCP server + its 3 tools; `--search-only` needs no LLM),
`python -m scripts.run_eval --generation --name groq` (generation benchmark), `python -m pytest` (41 tests).



## Data

The official plain-text documentation archives are downloaded from `docs.python.org/<version>/download.html`.
Only a subset is kept (see `src/config.py`):

- `tutorial/*` (whole tutorial)
- `library/`: os, pathlib, asyncio, asyncio-task, asyncio-runner, typing, json, re, datetime, collections,
  itertools, subprocess, logging, argparse
- `whatsnew/3.11` and `whatsnew/3.12` (3.12 only)

Each page is split into **sections** (one per heading). Every section carries its metadata:
`section_id` (stable, e.g. `3.12/library/asyncio-task#task-groups`), `version`, `doc_type`, `module`,
`doc_path`, `title`, `heading_path`, `level`, `source_url`.

## Chunking and index updates

- Sections longer than 1500 characters are split (150 characters of overlap); each chunk starts with
  a header such as `Python 3.12 | Coroutines and Tasks > Task Groups` so the embedding knows its context.
- Chunk ID = `<section_id>::<n>` (stable) and each chunk stores a SHA-256 `content_hash`.
- Chunks are stored in a local Chroma collection (`chroma_db/`) with the `BAAI/bge-small-en-v1.5` embeddings.
- On re-ingestion of a version: new IDs are added, changed hashes are updated, unchanged chunks are skipped,
  and IDs that no longer exist are deleted. No duplicates, and other versions are never touched.
- The same chunks are written to a **persistent keyword index** (SQLite FTS5, `data/keyword_index.sqlite`)
  used for BM25 search: nothing is rebuilt in memory when the assistant starts.

Current index: 1133 chunks (3.11) + 1291 chunks (3.12).
## Ingestion pipeline (data layer)

`python -m scripts.ingest [--versions 3.11 3.12] [--force-download]` runs six steps for each version:

| Step | Module | What it does |
|---|---|---|
| 1. Download | `archive.py`, `download.py` | Reads the official download page, finds the plain-text zip, downloads it once (skipped if already on disk, `--force-download` to refresh) and extracts only the pages of the project subset. The previous extraction is removed first, so no stale pages remain. |
| 2. Parse | `headings.py`, `section.py`, `parse.py` | Detects the Sphinx headings (one underline character per level), splits each page into sections and builds the stable `section_id`. A title that appears twice in a page gets a suffix (`#basic-use-2`); sections without body text and `[image]` placeholders are dropped. |
| 3. Save | `sections_io.py` | Writes the sections of a version to `data/processed/<version>_sections.jsonl`. |
| 4. Chunk | `chunk.py` | Splits long sections (1500 characters, 150 overlap), adds the context header and the SHA-256 `content_hash`. |
| 5. Vector index | `store.py`, `index.py` | Embeds with `BAAI/bge-small-en-v1.5` into Chroma; only new or changed chunks are embedded, removed ones are deleted. |
| 6. Keyword index | `keyword_index.py` | Rewrites the SQLite FTS5 (BM25) rows of the version. |

At the end, the script prints one summary per version: pages, sections per `doc_type`, chunks, and the
vector index changes (`added`, `updated`, `deleted`, `unchanged`).

Tests of this layer (no download and no embedding model needed, they use fakes):
`python -m pytest tests/test_parse.py tests/test_section.py tests/test_chunk_index.py tests/test_keyword_index.py`