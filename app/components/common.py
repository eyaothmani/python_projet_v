"""Shared helpers for rendering source documents."""
from collections import OrderedDict
from collections.abc import Iterable


DOC_TYPES = ("library", "tutorial", "whatsnew")


def group_sources(sources: Iterable[dict]) -> OrderedDict[str, list[dict]]:
    """Group sources by documentation type while preserving a stable display order."""
    groups = OrderedDict((doc_type, []) for doc_type in DOC_TYPES)
    for source in sources:
        section_id = source.get("section_id", "")
        parts = section_id.split("/", 2)
        doc_type = parts[1] if len(parts) > 1 else ""
        if doc_type == "tutorial":
            groups["tutorial"].append(source)
        elif doc_type == "whatsnew":
            groups["whatsnew"].append(source)
        else:
            groups["library"].append(source)
    return groups
