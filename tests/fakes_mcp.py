"""Test doubles for the MCP server: fake retriever and pipeline, and an in-memory MCP client."""
import json

import anyio
from langchain_core.documents import Document
from mcp.shared.memory import create_connected_server_and_client_session

from src.mcp_server import server


def fake_retrieve(query: str, version: str, k: int = 5) -> list[Document]:
    meta = {"version": version, "module": "itertools", "title": "Itertool Functions",
            "heading_path": "itertools > Itertool Functions", "score": 0.9,
            "source_url": f"https://docs.python.org/{version}/library/itertools.html"}
    return [Document(page_content="batched(iterable, n)", metadata=meta)] * k


def fake_ask(question: str, version: str = "auto", intent=None, versions=None) -> dict:
    """Same shape as the real final state, including the Document objects in `docs`."""
    return {"question": question, "intent": intent, "versions": versions or [version],
            "docs": fake_retrieve(question, "3.12", k=1), "answer": f"{intent} answer",
            "sources": [{"label": "[3.12 | whatsnew | distutils]", "url": "u", "cited": True, "version": "3.12"}]}


def call(tool: str, arguments: dict):
    """Open an in-memory client session to the server and call one tool."""
    async def run():
        async with create_connected_server_and_client_session(server.mcp) as session:
            return await session.list_tools(), await session.call_tool(tool, arguments)
    return anyio.run(run)


def data_of(result) -> dict:
    """Tool results are returned as JSON text content."""
    return json.loads(result.content[0].text)
