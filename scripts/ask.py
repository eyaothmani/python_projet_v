"""Ask the assistant a question from the command line.

Usage: python -m scripts.ask "How do I use a TaskGroup?" [--version 3.11|3.12|auto] [--intent compare]
Needs an LLM configured in .env.
"""
import argparse

from src.config import VERSIONS
from src.graph.runner import ask


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("question")
    parser.add_argument("--version", default="auto", choices=VERSIONS + ["auto"])
    parser.add_argument("--intent", choices=["search", "compare", "troubleshoot"])
    args = parser.parse_args()

    result = ask(args.question, version=args.version, intent=args.intent)
    print(f"Version(s): {', '.join(result['versions'])} | intent: {result['intent']} "
          f"| attempts: {result.get('attempts', 1)}\n")
    print(result["answer"])
    print("\nSources:")
    for source in result["sources"]:
        mark = "cited" if source["cited"] else "retrieved only"
        print(f"  {source['label']} ({mark}) {source['url']}")


if __name__ == "__main__":
    main()
