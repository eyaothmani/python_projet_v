"""Small helpers shared by the components: section ids, version chips, number format, grouping."""
from html import escape

DOC_TYPES = ("library", "tutorial", "whatsnew")


def doc_type(section_id: str) -> str:
    """"3.12/library/asyncio-task#task-groups" -> "library"."""
    return section_id.split("/")[1]


def page_name(section_id: str) -> str:
    """"3.12/library/asyncio-task#task-groups" -> "asyncio-task"."""
    return section_id.split("/", 2)[2].split("#")[0]


def spaced(number: int) -> str:
    """2424 -> "2 424"."""
    return f"{number:,}".replace(",", " ")


def version_chip(version: str) -> str:
    return f'<span class="ver v{version.replace(".", "")}">{escape(version)}</span>'


def group_sources(sources: list[dict]) -> dict[str, list[dict]]:
    """Sources grouped by documentation type, in a fixed column order."""
    groups = {name: [] for name in DOC_TYPES}
    for source in sources:
        groups.setdefault(doc_type(source["section_id"]), []).append(source)
    return groups
