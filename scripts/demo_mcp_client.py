"""Demo MCP client: starts the server over stdio, lists its tools and calls each of them.

Usage: python -m scripts.demo_mcp_client [--search-only]
--search-only calls only search_documentation (no LLM key needed).
"""
import argparse
import asyncio
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from src.config import ROOT_DIR

DEMO_CALLS = [
    ("search_documentation", {"query": "split an iterable into batches", "version": "3.12", "k": 3}),
    ("compare_versions", {"topic": "What changed in f-strings?", "version_a": "3.11", "version_b": "3.12"}),
    ("find_troubleshooting_steps", {"error_or_problem": "ModuleNotFoundError: No module named 'distutils'",
                                    "version": "3.12"}),
]


def print_result(result) -> None:
    """Print a tool result in a short, readable form."""
    if result.isError:
        print("  ERROR:", result.content[0].text)
        return
    data = json.loads(result.content[0].text)  # tools return their dict as JSON text
    if "results" in data:  # search_documentation
        for item in data["results"]:
            print(f"  {item['label']} score={item['score']} {item['url']}")
    else:
        print("  " + data["answer"].replace("\n", "\n  "))
        print("  Sources:", ", ".join(s["label"] for s in data["sources"] if s["cited"]))


async def run(search_only: bool) -> None:
    server = StdioServerParameters(command=sys.executable, args=["-m", "src.mcp_server.server"],
                                   cwd=str(ROOT_DIR), env=dict(os.environ))
    async with stdio_client(server) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        tools = await session.list_tools()
        print("Tools exposed by the server:", [tool.name for tool in tools.tools])

        for name, arguments in DEMO_CALLS[:1] if search_only else DEMO_CALLS:
            print(f"\n>>> {name}({arguments})")
            print_result(await session.call_tool(name, arguments))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # answers can contain characters (e.g. "♥") the Windows code page lacks
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--search-only", action="store_true", help="only call search_documentation")
    asyncio.run(run(parser.parse_args().search_only))


if __name__ == "__main__":
    main()
