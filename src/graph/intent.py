"""Intent classification: search, compare or troubleshoot.

- `keyword_intent`: rules on words such as "changed" or "error". Free and instantaneous; used as a
  fallback and as the baseline of the benchmark.
- `LLMIntentRouter`: one short LLM call (the question only, no documentation context). It understands
  phrasings the keyword lists miss; if the call fails or the reply is unclear, the keyword rules decide.

Measured on the 56 answerable evaluation questions: keywords 0.768, LLM router 0.839
(a nearest-example classifier on embeddings was also tried: 0.607, it captures the topic, not the intent).
"""
import re

from langchain_core.language_models.chat_models import BaseChatModel

from src.graph.citations import strip_reasoning

INTENTS = ("search", "compare", "troubleshoot")
COMPARE_WORDS = ("compare", "difference", "differ", "changed", "change between", "versus", " vs ")
TROUBLESHOOT_WORDS = ("error", "exception", "traceback", "fails", "failing", "not working", "warning")

ROUTER_PROMPT = """Classify the developer question about the Python documentation into exactly one intent:
- search: how to do something, or what a function / module / feature does
- compare: what changed, was added, removed or differs between Python versions, or what is new in a release
- troubleshoot: an error message, an exception or a problem the developer wants to fix
Reply with one word only: search, compare or troubleshoot.

Question: {question}"""


def keyword_intent(question: str) -> str:
    """Keyword rules (baseline and fallback)."""
    text = f" {question.lower()} "
    if any(word in text for word in COMPARE_WORDS):
        return "compare"
    if any(word in text for word in TROUBLESHOOT_WORDS):
        return "troubleshoot"
    return "search"


class LLMIntentRouter:
    """Ask the LLM for the intent; fall back to the keyword rules on failure."""

    def __init__(self, llm: BaseChatModel):
        self.llm = llm

    def __call__(self, question: str) -> str:
        try:
            reply = strip_reasoning(self.llm.invoke(ROUTER_PROMPT.format(question=question)).content).lower()
        except Exception:  # API error or quota: the assistant must still answer
            return keyword_intent(question)
        found = re.findall("|".join(INTENTS), reply)
        return found[0] if found else keyword_intent(question)
