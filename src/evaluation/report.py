"""Benchmark files: one row per question (CSV, JSONL to resume a run) and tables per question type (Markdown)."""
import csv
import json
from pathlib import Path
from statistics import mean

TYPE_ORDER = ("lookup", "version_specific", "comparison", "troubleshooting", "out_of_scope")


def write_csv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    columns = list(dict.fromkeys(key for row in rows for key in row))
    with open(path, "w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def append_jsonl(row: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as out:
        out.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def summarize(rows: list[dict], metrics: list[str]) -> list[dict]:
    """Mean of each metric per question type, then for all questions ("-" when no row has the metric)."""
    groups = [(t, [r for r in rows if r["type"] == t]) for t in TYPE_ORDER] + [("ALL", rows)]
    table = []
    for name, group in groups:
        if not group:
            continue
        line = {"type": name, "n": len(group)}
        for metric in metrics:
            values = [r[metric] for r in group if metric in r]
            line[metric] = round(mean(values), 3) if values else "-"
        table.append(line)
    return table


def markdown_table(table: list[dict]) -> str:
    columns = list(table[0])
    lines = ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    lines += ["| " + " | ".join(str(line[c]) for c in columns) + " |" for line in table]
    return "\n".join(lines)
