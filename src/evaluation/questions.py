"""The evaluation set (eval/questions.json) and its checks against the processed documentation."""
import json
from dataclasses import dataclass
from pathlib import Path

from src.config import PROCESSED_DIR, ROOT_DIR

QUESTIONS_PATH = ROOT_DIR / "eval" / "questions.json"
TYPES = ("lookup", "version_specific", "comparison", "troubleshooting", "out_of_scope")


@dataclass
class Question:
    id: str
    type: str  # one of TYPES
    version: str  # version the question is asked for
    question: str
    intent: str | None  # expected intent (None for out-of-scope questions)
    expected_sections: list[str]  # section ids that answer it
    keywords: list[str]  # words a correct answer should contain

    @property
    def answerable(self) -> bool:
        return self.type != "out_of_scope"


def load_questions(path: Path = QUESTIONS_PATH) -> list[Question]:
    return [Question(**item) for item in json.loads(path.read_text(encoding="utf-8"))]


def load_section_texts(versions: list[str], processed_dir: Path = PROCESSED_DIR) -> dict[str, str]:
    """section_id -> title and text of every processed section (written by python -m scripts.ingest)."""
    texts = {}
    for version in versions:
        path = processed_dir / f"{version}_sections.jsonl"
        if not path.exists():
            raise FileNotFoundError(f"{path} is missing: run python -m scripts.ingest first.")
        for line in path.read_text(encoding="utf-8").splitlines():
            section = json.loads(line)
            texts[section["section_id"]] = section["title"] + "\n" + section["text"]
    return texts


def check_questions(questions: list[Question], sections: dict[str, str]) -> list[str]:
    """Problems that would make the benchmark wrong: unknown type, answerable question without an expected
    section, expected section missing or of another version, keyword found in none of the expected sections."""
    problems = []
    for q in questions:
        if q.type not in TYPES:
            problems.append(f"{q.id}: unknown type {q.type!r}")
        if q.answerable and not q.expected_sections:
            problems.append(f"{q.id}: no expected section")
        for section_id in q.expected_sections:
            if section_id not in sections or not section_id.startswith(q.version + "/"):
                problems.append(f"{q.id}: expected section {section_id} does not exist in {q.version}")
        text = "\n".join(sections.get(s, "") for s in q.expected_sections).lower()
        problems += [f"{q.id}: keyword {k!r} is in none of its expected sections"
                     for k in q.keywords if k.lower() not in text]
    return problems
