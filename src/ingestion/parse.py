"""Split one plain-text documentation page into sections (one per heading) with their metadata."""
from src.config import DOCS_BASE_URL
from src.ingestion.headings import clean_text, find_headings
from src.ingestion.section import Section, module_name, slugify


def unique_id(base_id: str, used_ids: set[str]) -> str:
    """Add a counter when the same title appears twice in a page ("...#basic-use-2")."""
    section_id, k = base_id, 2
    while section_id in used_ids:
        section_id, k = f"{base_id}-{k}", k + 1
    used_ids.add(section_id)
    return section_id


def parse_text(text: str, version: str, doc_path: str) -> list[Section]:
    """Split one page into sections. Sections without body text (pure containers) are dropped."""
    lines = text.splitlines()
    headings = find_headings(lines)
    sections: list[Section] = []
    used_ids: set[str] = set()
    stack: list[tuple[int, str]] = []  # (level, title) of the current heading ancestors

    for n, (start, level, title) in enumerate(headings):
        end = headings[n + 1][0] if n + 1 < len(headings) else len(lines)
        stack = [(lvl, t) for lvl, t in stack if lvl < level] + [(level, title)]
        heading_path = [t for _, t in stack]
        body = clean_text(lines[start + 2 : end])
        if not body:
            continue
        sections.append(Section(
            section_id=unique_id(f"{version}/{doc_path}#{slugify(' '.join(heading_path[1:]) or title)}", used_ids),
            version=version,
            doc_type=doc_path.split("/", 1)[0],
            module=module_name(doc_path),
            doc_path=doc_path,
            title=title,
            heading_path=heading_path,
            level=level,
            text=body,
            source_url=f"{DOCS_BASE_URL}/{version}/{doc_path}.html",
        ))
    return sections
