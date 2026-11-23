"""Benchmark of the assistant on eval/questions.json (results in eval/results/).

Usage: python -m scripts.run_eval                          retrieval: vector (baseline) and hybrid, no LLM needed
       python -m scripts.run_eval --generation --name groq  full pipeline with the LLM of .env [--resume]
Refuses to run if an expected section does not exist or a keyword is in none of its expected sections.
"""
import argparse
import sys

from src.config import ROOT_DIR, VERSIONS
from src.evaluation import generation_eval, retrieval_eval
from src.evaluation.generation_run import run_generation
from src.evaluation.questions import check_questions, load_questions, load_section_texts
from src.evaluation.report import markdown_table, summarize, write_csv
from src.graph.intent import keyword_intent

RESULTS = ROOT_DIR / "eval" / "results"


def retrieval_benchmark(questions) -> str:
    answerable = [q for q in questions if q.answerable]
    keywords_ok = sum(keyword_intent(q.question) == q.intent for q in answerable) / len(answerable)
    parts = [f"# Retrieval benchmark ({len(answerable)} answerable questions)\n",
             f"Intent accuracy of the keyword rules (fallback router): {keywords_ok:.3f}\n"]
    for mode in ("vector", "hybrid"):
        rows = retrieval_eval.evaluate_retrieval(questions, mode)
        write_csv(rows, RESULTS / f"retrieval_{mode}.csv")
        parts.append(f"## {mode}\n\n{markdown_table(summarize(rows, retrieval_eval.METRICS))}\n")
    return "\n".join(parts)


def generation_benchmark(questions, name: str, resume: bool) -> str:
    from src.graph.runner import ask  # needs the LLM settings of .env

    out = RESULTS / name
    rows = run_generation(questions, lambda q: ask(q.question, **generation_eval.ask_args(q)),
                          out / "generation.jsonl", resume)
    write_csv(rows, out / "generation.csv")
    table = markdown_table(summarize(rows, generation_eval.METRICS))
    return f"# Generation benchmark: {name} ({len(rows)} questions)\n\n{table}\n"


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--generation", action="store_true", help="run the full pipeline (needs an LLM)")
    parser.add_argument("--name", default="run", help="results folder of a generation run, e.g. groq")
    parser.add_argument("--resume", action="store_true", help="continue a stopped generation run")
    args = parser.parse_args()
    questions = load_questions()
    if problems := check_questions(questions, load_section_texts(VERSIONS)):
        sys.exit("Invalid evaluation set:\n" + "\n".join(problems))
    report = generation_benchmark(questions, args.name, args.resume) if args.generation else retrieval_benchmark(questions)
    path = RESULTS / (f"{args.name}/generation.md" if args.generation else "retrieval.md")
    path.write_text(report, encoding="utf-8")
    print(report + f"\nSaved in {path.relative_to(ROOT_DIR)}")


if __name__ == "__main__":
    main()
