# Versioned Technical Documentation Assistant

A RAG assistant that answers questions about the **Python 3.11** and **Python 3.12** documentation,
always from the **correct version**, with citations. End-of-course project, *AI Engineering* module.

**Documentation:** [architecture](docs/ARCHITECTURE.md) · [technical report (LaTeX)](report/main.tex) ·
[demo script](docs/DEMO_SCRIPT.md) · [defense Q&A](docs/DEFENSE_QA.md) ·
[specification (Word)](docs/Cahier_des_Charges.docx) · [team guide](docs/GUIDE_EQUIPE.md) ·
[technical guide (FR)](docs/GUIDE_TECHNIQUE.md) · [presentation](docs/Presentation_soutenance.pptx)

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
`python -m scripts.run_eval --generation --name groq` (generation benchmark), `python -m pytest` (66 tests).
Requires Python 3.10 or later: tested locally with Python 3.13 (torch 2.15, chromadb 1.5.9,
langgraph 1.2.24, mcp 1.30, streamlit 1.67, sentence-transformers 6.3); GitHub Actions runs the tests on
Python 3.10 and 3.12 (`.github/workflows/tests.yml`).

### LLM configuration

Copy `.env.example` to `.env`. Any OpenAI-compatible API works (default: Groq, free); Amazon Bedrock
(e.g. Claude Haiku) is selected with `LLM_PROVIDER=bedrock` and uses the credentials from `aws configure`.
Switching provider never requires a code change. A second settings file can be selected with `ENV_FILE`,
e.g. `ENV_FILE=.env.gemini` for Gemma 4 through the Gemini API (all `.env.*` files except the example are
ignored by Git).

Running `python -m scripts.ingest` again only re-embeds chunks whose content changed
(about 30 s when nothing changed). Embeddings use 4 CPU threads (`EMBEDDING_THREADS` in `src/config.py`).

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

## Retrieval and evaluation

`src/retrieval/retriever.py` always searches **one version only** (`filter={"version": ...}`), so results
never mix 3.11 and 3.12. Two modes:

- `vector` (baseline): semantic search with the bge embeddings;
- `hybrid` (default): vector search (with the bge query instruction) + BM25 keyword search (SQLite FTS5),
  fused with Reciprocal Rank Fusion **at section level** (a section counts once per ranking, and the LLM gets
  its best-ranked chunk). BM25 finds exact names such as `json.loads` or `getLogger`.

For the answer, the two best sections also get their **neighbouring chunks** (just before and after the
retrieved one), so a detail cut at a chunk boundary is not lost (`retrieve_with_context`).

### Evaluation set

`eval/questions.json`: **60 questions** written from the downloaded docs — 22 lookup, 14 version-specific,
10 comparison, 10 troubleshooting and 4 out-of-scope (must be refused). Each has its version, the section(s)
that answer it and keywords a correct answer should contain. `scripts/run_eval.py` refuses to run if an
expected section does not exist or if a keyword does not appear in its expected section.
The first version of the set was not kept in the repository; the current one was rebuilt with the same
types and sizes, and every number below marked *current set* comes from it.

### Metrics

- Retrieval: **Recall@k** (an expected section is in the top k, k = 1, 3, 5) and **MRR**.
- Generation (no LLM judge, every metric is a simple check on the answer): has a citation, cites the
  expected section, keyword coverage, false refusals, correct refusals on out-of-scope questions,
  citations of the wrong version.

### Retrieval results (current set, 56 answerable questions)

`python -m scripts.run_eval` (no LLM, about 1 minute on CPU); per type in `eval/results/retrieval.md`.

| mode | Recall@1 | Recall@3 | Recall@5 | MRR | wrong-version chunks |
|---|---|---|---|---|---|
| vector (baseline) | **0.661** | 0.875 | 0.911 | **0.774** | 0 |
| **hybrid: vector + BM25 in SQLite FTS5 (current)** | 0.589 | **0.893** | **0.982** | 0.751 | 0 |

With hybrid search the right section is in the top 5 for **55 of the 56 questions**, which is what matters
since the LLM receives the top 5 sections (vector search misses 5). The miss is a troubleshooting question
(`argparse error: unrecognized arguments`): the expected section (partial parsing) does not contain the
error message. The first position is less often right with hybrid search (Recall@1 0.589). Not one of the
retrieved chunks comes from the other version.

Earlier experiments, on the first version of the set: removing English stop words from the query was worse
(MRR 0.757 against 0.778); a cross-encoder reranker (`ms-marco-MiniLM-L-6-v2`) on the hybrid top 20 was
**rejected** (MRR 0.732 and 4.6 s per question on CPU; it is trained on web search, not on documentation).

### Intent routing (56 answerable questions)

| method | first set | current set |
|---|---|---|
| keyword rules (fallback) | 0.768 | 0.857 |
| nearest example on embeddings (rejected: captures the topic, not the intent) | 0.607 | - |
| **LLM router** (Groq `gpt-oss-120b`, one short call, current) | **0.839** | `--generation` run |

The keyword accuracy is printed by `python -m scripts.run_eval`; the LLM router accuracy is the
`intent_ok` column of a generation run.

The two generation tables below were measured on the **first version of the set** (same types and sizes).
To measure the current set: `python -m scripts.run_eval --generation --name groq` (needs the LLM key).

### Generation results (baseline: vector retrieval, Groq `openai/gpt-oss-120b`, 60 questions)

| type | n | has citation | cites expected section | keyword coverage | false refusals | correct refusals | wrong-version citations |
|---|---|---|---|---|---|---|---|
| lookup | 22 | 1 | 0.909 | 1.0 | 0 | - | 0 |
| version_specific | 14 | 1 | 1 | 0.929 | 0 | - | 0 |
| comparison | 10 | 1 | 0.9 | 0.85 | 0 | - | 0 |
| troubleshooting | 10 | 1 | 0.6 | 0.95 | 0 | - | 0 |
| out_of_scope | 4 | - | - | - | - | 1 | 0 |
| ALL | 60 | 1 | 0.875 | 0.946 | 0 | 1 | 0 |

### Generation results (final pipeline, Gemma 4 `gemma-4-26b-a4b-it` via the Gemini API, 60 questions)

| type | n | has citation | cites expected section | keyword coverage | false refusals | correct refusals | wrong-version citations | intent accuracy |
|---|---|---|---|---|---|---|---|---|
| lookup | 22 | 1 | 0.955 | 0.955 | 0 | - | 0 | 1 |
| version_specific | 14 | 1 | 1 | 1.0 | 0 | - | 0 | 1 |
| comparison | 10 | 1 | 1 | 1.0 | 0 | - | 0 | 0.9 |
| troubleshooting | 10 | 1 | 0.8 | 1.0 | 0 | - | 0 | 0.8 |
| out_of_scope | 4 | - | - | - | - | 1 | 0 | - |
| ALL | 60 | 1 | **0.946** | **0.982** | 0 | 1 | 0 | 0.946 |

+7 points of "cites expected section" over the baseline (0.875). `check_answer` sent 4 answers back for a
second try — the 4 out-of-scope questions, refused although passages were retrieved — and the model refused
again each time, which is the expected behaviour. About 40 s per question (Gemma writes its reasoning first).
The same benchmark with Groq on the final pipeline: `python -m scripts.run_eval --generation --name groq`.

Files: `eval/results/retrieval.md` and `retrieval_<mode>.csv` (one row per question), and for a generation
run `eval/results/<name>/generation.md`, `.csv` and `.jsonl` (the rows already done, used by `--resume`).
The free Groq tier allows ~200k tokens per day (about 60 questions); `--resume` continues a stopped run.

### Limitations

- The questions were written by the project authors, who knew the expected sections: results are optimistic.
- Expected sections are not exhaustive: an answer can cite another correct section and count as a miss.
- Keyword coverage checks words, not meaning; a correct answer phrased differently can lose points.
- Citation rules are followed most of the time but not always; `check_answer` retries once when an answer
  has no valid citation, but does not check every sentence.
- The baseline generation numbers above were measured before the improvements (hybrid retrieval, neighbouring
  chunks, LLM router, `check_answer`, Unicode normalization of citations).
- The LLM router adds one short LLM call per question (about 1.5 s with Groq).
- 3.11 vs 3.12 comparisons depend on the "What's New" pages; topics they do not mention are harder.

## LangGraph pipeline

```mermaid
graph LR
  START --> detect_version --> classify_intent
  detect_version -- version not indexed --> refuse_version --> END
  classify_intent -- search / troubleshoot --> retrieve --> generate_answer
  classify_intent -- compare --> retrieve_both --> generate_answer
  generate_answer --> check_answer
  check_answer -- retry once --> generate_answer
  check_answer -- accepted --> END
```

- `detect_version`: version chosen by the user, else versions written in the question, else the latest.
  A question that only names a version that is not indexed ("What is new in Python 3.13?") goes to
  `refuse_version`, which says so without retrieval or LLM call. When the question names a version that
  was not searched (3.11 selected but "3.12" in the question), the result has a `notice`, shown as a
  warning in the page and returned by the MCP tools.
- `classify_intent`: **LLM router** (one short call, the question only) → `search`, `compare` or
  `troubleshoot`; keyword rules decide if the call fails. Two versions in the question always mean `compare`.
- `retrieve` / `retrieve_both`: hybrid, version-filtered search with neighbouring chunks.
- `generate_answer`: the prompt allows answers **only from the retrieved context**, requires a citation
  `[version | module | section]` after each statement, and an "I don't know" answer when the context is not enough.
- `check_answer`: rejects an answer with no valid citation, made only of source labels, with a citation of a
  version that was not asked, or that refuses although passages were retrieved; the graph then **loops back once** to `generate_answer`
  with the reason (`attempts` ≤ 2). If the second answer still breaks a rule, it is kept but flagged
  (`unresolved`: shown as NOT VERIFIED in the interface and returned by the MCP tools); a second refusal is final.

Each returned source has a `cited` flag: true when the answer cites it. Detection tolerates shortened
titles (`[3.12 | whatsnew | PEP 701]`), special Unicode spaces and hyphens, and the inline reasoning
(`<thought>`, `<think>`) some open models return is removed first.

## MCP server

`src/mcp_server/server.py` uses the official `mcp` SDK (FastMCP, stdio transport) and exposes 3 read-only tools:

| Tool | Arguments | Needs LLM |
|---|---|---|
| `search_documentation` | `query`, `version`, `k=5` | no (retrieval only) |
| `compare_versions` | `topic`, `version_a="3.11"`, `version_b="3.12"` | yes |
| `find_troubleshooting_steps` | `error_or_problem`, `version` | yes |

`scripts/demo_mcp_client.py` starts the server as a subprocess, lists the tools and calls each one.
The server loads the embedding model **before** serving: on Windows, loading torch while the stdio
transport is already reading stdin can deadlock.

The server can also be added to any MCP client (e.g. Claude Desktop) with the command
`<project>/.venv/Scripts/python -m src.mcp_server.server` and the project folder as working directory.

## Web interface

`app/` (Streamlit), in the style of an enterprise knowledge workspace:

- **Ask** mode with a version selector (`auto`, `3.11`, `3.12`) and **Compare** mode (both versions);
- the cited answer with the detected version(s) and intent, and a warning when the question names a
  version that was not searched;
- a **source map**: retrieved sections grouped by type (library / tutorial / whatsnew), each marked
  *cited in the answer* or *retrieved only*, with an **Inspect** button;
- an **inspector**: metadata, score, excerpt and link of the selected source, the four checks of
  `check_answer`, and the **pipeline trace**, filled node by node while LangGraph runs (`run_with_trace`).

The embedding model and the graph are loaded once (`st.cache_resource`); errors (missing `.env`,
API quota) are shown in the page as a short message instead of crashing it (provider details go to the
server log only). Questions longer than 2,000 characters are refused (`MAX_QUESTION_CHARS`, also in the MCP tools). The server only listens on `localhost`
(`.streamlit/config.toml`): other computers on the network cannot use the app or its LLM quota.

## Project structure

Every source file is short and has one job.

```
src/config.py                  paths, versions, page subset, chunking and embedding settings
src/validation.py              question checks (empty, longer than 2,000 characters)
src/llm.py                     chat model from .env (OpenAI-compatible or Bedrock)
src/ingestion/                 archive.py, download.py (subset), headings.py, section.py, parse.py,
                               sections_io.py, chunk.py, store.py (Chroma), index.py (updates),
                               keyword_index.py (SQLite FTS5)
src/retrieval/                 vector.py, fusion.py (RRF), retriever.py (vector / hybrid), context.py (neighbours)
src/graph/                     state.py, versions.py, routing.py, intent.py, prompts.py, answering.py (check_answer),
                               citations.py, sources.py, workflow.py (graph), runner.py (ask, trace)
src/evaluation/                metrics.py, questions.py, retrieval_eval.py, generation_eval.py,
                               generation_run.py, report.py
src/mcp_server/                server.py (3 tools), formatting.py
app/                           streamlit_app.py, pipeline.py, errors.py, views/, components/, styles/
scripts/                       ingest.py, ask.py, run_eval.py, demo_mcp_client.py
tests/                         one file per topic + shared fakes (66 tests)
eval/                          60 evaluation questions and results (CSV + Markdown)
docs/, report/                 documentation (ARCHITECTURE.md), presentation, LaTeX report
.github/workflows/             tests on every push (GitHub Actions)
data/, chroma_db/              generated data and indexes (not committed)
```
