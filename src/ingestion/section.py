"""The Section model: one documentation section and the metadata used for filtering and citations."""
import re
from dataclasses import dataclass


@dataclass
class Section:
    section_id: str  # stable, e.g. "3.12/library/asyncio-task#task-groups"
    version: str
    doc_type: str  # tutorial | library | whatsnew
    module: str  # e.g. "asyncio" for library/asyncio-task, "tutorial" for tutorial pages
    doc_path: str  # e.g. "library/asyncio-task"
    title: str
    heading_path: list[str]  # titles from the page title down to this section
    level: int
    text: str
    source_url: str


def slugify(text: str) -> str:
    """Turn a title into a short, stable, URL-like identifier."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def module_name(doc_path: str) -> str:
    """Return the module a page documents ("library/asyncio-task" -> "asyncio")."""
    doc_type, page = doc_path.split("/", 1)
    return page.split("-")[0] if doc_type == "library" else doc_type
