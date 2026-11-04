"""Read the extracted pages of a version and save its sections as JSONL."""
import json
from dataclasses import asdict
from pathlib import Path

from src.config import PROCESSED_DIR, RAW_DIR
from src.ingestion.parse import parse_text
from src.ingestion.section import Section


def parse_version(version: str) -> list[Section]:
    """Parse every extracted page of a version (data/raw/<version>/docs/**/*.txt)."""
    docs_dir = RAW_DIR / version / "docs"
    sections = []
    for path in sorted(docs_dir.rglob("*.txt")):
        doc_path = path.relative_to(docs_dir).with_suffix("").as_posix()
        sections.extend(parse_text(path.read_text(encoding="utf-8"), version, doc_path))
    return sections


def save_sections(sections: list[Section], version: str) -> Path:
    """Write the sections of a version to data/processed/<version>_sections.jsonl."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out_path = PROCESSED_DIR / f"{version}_sections.jsonl"
    with open(out_path, "w", encoding="utf-8") as out:
        for section in sections:
            out.write(json.dumps(asdict(section), ensure_ascii=False) + "\n")
    return out_path
