# Architecture

VersionDocs answers questions about the **Python 3.11** and **Python 3.12** documentation and never mixes the
two versions. This page describes how the code is organised and why. Commands and measured results are in the
[README](../README.md).

## Layers

```mermaid
graph TD
  subgraph Entry points
    UI["app/ — Streamlit page"]
    MCP["src/mcp_server/ — 3 MCP tools (stdio)"]
    CLI["scripts/ — ask, ingest, run_eval, demo_mcp_client"]
  end
  subgraph Core["src/ (knows nothing about the entry points)"]
    G["graph/ — LangGraph pipeline"]
    R["retrieval/ — version-filtered hybrid search"]
    I["ingestion/ — download, parse, chunk, index"]
    E["evaluation/ — benchmark"]
    L["llm.py — chat model from .env"]
    V["validation.py — question checks"]
  end
  UI --> G
  MCP --> G
  MCP --> R
  CLI --> G
  CLI --> I
  CLI --> E
  G --> R
  G --> L
  E --> R
  R --> I
```

- The three entry points are thin: they build the input, call `src.graph.runner.ask` / `run_with_trace`
  (or `retrieve` for `search_documentation`) and format the result. All the rules live in `src/`.
- `src/` never imports `app/` or `scripts/`.
- Every component that costs time or money is passed in: `build_graph(llm, retrieve_fn, k, intent_fn)` takes
  the LLM, the retriever and the intent router, so the tests run the real graph with fakes
  (`tests/fakes_graph.py`): no API key, no index, no model download.

## Ingestion (offline, `python -m scripts.ingest`)

```text
docs.python.org/<version>/download.html
  -> archive.py        plain-text zip of the version
  -> download.py       keeps only the project subset (src/config.py: DOC_SUBSET); refuses paths that leave the folder
  -> parse.py          pages -> sections (headings, levels, stable ids such as 3.12/library/asyncio-task#task-groups)
  -> sections_io.py    data/processed/<version>_sections.jsonl
  -> chunk.py          chunks of 1500 characters (overlap 150), id "<section_id>::<n>", content hash
  -> index.py          Chroma: add / update / delete by id and hash (a re-run re-embeds nothing that did not change)
  -> keyword_index.py  SQLite FTS5 (BM25) table, rewritten per version
```

Each chunk keeps flat metadata (version, module, section title, heading path, URL, chunk index, hash). The
version is the key of the core rule: every search filters on it.

## Retrieval (`src/retrieval/`)

- `retriever.retrieve(query, version, k, mode)` only ever searches **one** version
  (`filter={"version": ...}` in Chroma, `version = ?` in SQLite).
- `mode="hybrid"` (default): 20 vector candidates (bge query instruction) + 20 BM25 candidates, fused with
  Reciprocal Rank Fusion **at section level** (`fusion.py`): a section counts once per ranking and keeps its
  best chunk. `mode="vector"` is the baseline of the benchmark.
- `context.retrieve_with_context` adds the chunks just before and after the retrieved one for the two best
  sections, so a detail cut at a chunk boundary reaches the LLM.
- The embedding model (`BAAI/bge-small-en-v1.5`) is read from the local cache first (`ingestion/store.py`),
  so the app starts without internet once it has been downloaded.

## Answer pipeline (`src/graph/`)

```mermaid
graph LR
  START --> detect_version
  detect_version -- indexed version --> classify_intent
  detect_version -- only a version that is not indexed --> refuse_version --> END
  classify_intent -- search / troubleshoot --> retrieve --> generate_answer
  classify_intent -- compare --> retrieve_both --> generate_answer
  generate_answer --> check_answer
  check_answer -- rule broken, first attempt --> generate_answer
  check_answer -- accepted or second attempt --> END
```

| Node | Module | Reads | Writes |
|---|---|---|---|
| `detect_version` | `versions.py` | question, requested_version, versions | versions, unsupported |
| `refuse_version` | `versions.py` | unsupported | answer, sources, docs, attempts |
| `classify_intent` | `routing.py`, `intent.py` | question, versions, intent | intent |
| `retrieve` / `retrieve_both` | `routing.py` | question, versions | docs (and versions for a comparison) |
| `generate_answer` | `answering.py`, `prompts.py`, `sources.py` | docs, intent, feedback | answer, sources, attempts |
| `check_answer` | `answering.py`, `citations.py` | answer, sources, versions, attempts | feedback, unresolved |

The state is one `TypedDict` (`state.py`); each node returns only the keys it changes. After the run,
`runner.with_notice` adds `notice` when the question names a version that was not searched (for example 3.11
selected while the question says 3.12, or "Python 3.10" next to "3.12").

Rules checked by `check_answer` (one retry, then the answer is kept and flagged as `unresolved`):

1. it does not refuse although passages were retrieved;
2. it explains something besides its source labels;
3. it cites at least one retrieved section with its exact label `[version | module | section]`;
4. it cites no version other than the one(s) searched.

The intent router is one short LLM call on the question only; keyword rules decide when the call fails or
the reply is unclear, and two versions named in the question always mean `compare`.

## Entry points

- **Web page** (`app/`): `streamlit_app.py` composes `views/` (Streamlit widgets) and `components/` (HTML
  strings, every value escaped with `html.escape`). `pipeline.py` loads the model once (`st.cache_resource`),
  re-reads the index size every 30 s and streams the LangGraph updates into the trace. Errors are shown as a
  short message (`errors.py`); the details only go to the server log. The server listens on `localhost` only
  (`.streamlit/config.toml`).
- **MCP server** (`src/mcp_server/`): FastMCP over stdio with `search_documentation`, `compare_versions` and
  `find_troubleshooting_steps`. Inputs are checked (`formatting.py`: version, `1 <= k <= 20`;
  `validation.py`: question length) and the answer is returned as JSON without the `Document` objects. The
  embedding model is loaded before serving (on Windows, loading torch while stdio is read deadlocks).
- **Command line** (`scripts/`): `ingest`, `ask`, `run_eval`, `demo_mcp_client`.

## Evaluation (`src/evaluation/`, `python -m scripts.run_eval`)

`eval/questions.json` holds 60 questions (22 lookup, 14 version-specific, 10 comparison, 10 troubleshooting,
4 out of scope) with their version, expected sections and keywords. `questions.py` refuses the set if an
expected section does not exist or a keyword is in none of its expected sections. `retrieval_eval.py`
computes Recall@1/3/5 and MRR on distinct sections for both retrieval modes (no LLM); `generation_eval.py`
scores the answers of the full pipeline with simple checks (no LLM judge); `generation_run.py` saves each
row at once, so a run stopped by a daily quota continues with `--resume`. Results go to `eval/results/`.

## Configuration and security

- `src/config.py`: paths, versions, page subset, chunk sizes, retrieval mode, question length limit.
- `.env` (never committed, see `.env.example`): `LLM_PROVIDER`, `LLM_MODEL`, `LLM_BASE_URL`, `LLM_API_KEY`;
  any OpenAI-compatible API or Amazon Bedrock, without code change.
- Input limits: question length (UI, CLI and MCP), number of MCP passages, supported versions.
- The archive extraction refuses entries that would be written outside `data/raw/<version>/docs`.
- The LLM only sees retrieved documentation and the question; its answer is rendered as Markdown (no raw HTML).

## Tests

`python -m pytest` runs one file per topic with shared fakes (`tests/fakes_*.py`): ingestion, keyword index,
fusion, retriever, routing and versions, citations, answer checks, MCP server (real in-memory MCP session),
UI components, the whole Streamlit page (`streamlit.testing`), settings and benchmark. GitHub Actions runs
them on Python 3.10 and 3.12 (`.github/workflows/tests.yml`). `tests/test_code_size.py` keeps every source
file at 60 lines or fewer.
