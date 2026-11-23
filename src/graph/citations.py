"""Reading the LLM answer: inline reasoning, look-alike characters, citations and refusals."""
import re
import unicodedata

CITATION = re.compile(r"\[(\d+\.\d+) \| ([^|\]]+?) \| ([^\]]+?)\]")
REASONING_BLOCK = re.compile(r"<(thought|think)>.*?</\1>", re.DOTALL)
WORD = re.compile(r"[A-Za-z]{2,}")
MIN_EXPLANATION_WORDS = 2  # e.g. ">>> [3.12 | tutorial | Interactive Mode]" alone has none


def strip_reasoning(answer: str) -> str:
    """Remove the inline reasoning some open models return before the answer
    (<thought>...</thought> for Gemma, <think>...</think> for DeepSeek/Qwen)."""
    answer = REASONING_BLOCK.sub("", answer)
    for closing in ("</thought>", "</think>"):  # opening tag cut off: keep what follows the last closing tag
        if closing in answer:
            answer = answer.rsplit(closing, 1)[1]
    return answer.strip()


def normalize_citations(answer: str) -> str:
    """Some models write 【...】 instead of [...]; use one citation format everywhere."""
    return answer.replace("【", "[").replace("】", "]")


def normalize_text(text: str) -> str:
    """Replace look-alike characters some models write: special spaces (e.g. U+202F, via NFKC)
    and non-ASCII hyphens (U+2010, U+2011), so text comparisons work."""
    return unicodedata.normalize("NFKC", text).replace("‐", "-").replace("‑", "-")


def is_refusal(answer: str) -> bool:
    """True if the assistant said it does not know (the answer required by the prompt)."""
    return answer.strip().strip('"').lower().startswith("i don't know")


def cited_versions(answer: str) -> list[str]:
    """Versions of every citation [version | module | section] in the answer."""
    return [version for version, _, _ in CITATION.findall(normalize_text(answer))]


def is_cited(meta: dict, answer: str) -> bool:
    """True if the answer cites this section. Shortened titles are accepted
    (e.g. "[3.12 | whatsnew | PEP 701]" for "PEP 701: Syntactic formalization of f-strings")."""
    for version, module, title in CITATION.findall(normalize_text(answer)):
        if version == meta["version"] and module.strip() == meta["module"]:
            if meta["title"].lower().startswith(title.strip().lower()):
                return True
    return False


def has_explanation(answer: str) -> bool:
    """True if the answer says something besides its citation labels."""
    return len(WORD.findall(CITATION.sub("", normalize_text(answer)))) >= MIN_EXPLANATION_WORDS
