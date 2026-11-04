"""Test doubles for the graph: a fake retriever and fake LLMs (no API key, no model)."""
from langchain_core.documents import Document
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from src.graph.workflow import build_graph

CITED = "Use a TaskGroup [3.12 | asyncio | Task Groups]."


def fake_retrieve(query: str, version: str, k: int) -> list[Document]:
    """Return k fake chunks of the requested version and record the call."""
    fake_retrieve.calls.append(version)
    return [
        Document(
            page_content=f"Text {i} of Python {version}.",
            metadata={"version": version, "module": "asyncio", "title": "Task Groups",
                      "heading_path": "Coroutines and Tasks > Task Groups",
                      "section_id": f"{version}/library/asyncio-task#s{i}",
                      "source_url": f"https://docs.python.org/{version}/library/asyncio-task.html"},
        )
        for i in range(k)
    ]


def make_graph(*answers: str):
    """Graph whose LLM returns `answers` in order (default: one cited answer)."""
    fake_retrieve.calls = []
    return build_graph(FakeListChatModel(responses=list(answers) or [CITED]), retrieve_fn=fake_retrieve, k=4)


class BrokenLLM:
    """LLM whose API call fails (quota, network)."""

    def invoke(self, prompt):
        raise RuntimeError("API down")
