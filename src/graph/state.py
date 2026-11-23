"""State shared by the nodes of the graph. Each node reads some keys and returns the keys it updates."""
from typing import TypedDict

from langchain_core.documents import Document


class AssistantState(TypedDict, total=False):
    question: str
    requested_version: str  # "3.11", "3.12" or "auto" (chosen by the user)
    intent: str  # "search", "compare" or "troubleshoot"
    versions: list[str]  # versions to search: one, or two for a comparison
    docs: list[Document]  # retrieved chunks
    answer: str
    sources: list[dict]  # one entry per retrieved section (version, module, section, url, cited)
    attempts: int  # number of generations (2 when check_answer asked for a corrected answer)
    feedback: str  # why check_answer rejected the last answer ("" when it is accepted)
    unresolved: str  # rule the final answer still breaks once the retry is used up ("" when none)
    notice: str  # the question names a version that was not searched (shown with the answer)
    unsupported: list[str]  # versions named in the question that are not indexed (the graph refuses)
