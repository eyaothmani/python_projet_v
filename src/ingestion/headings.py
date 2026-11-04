"""Find the headings of a plain-text Sphinx page.

The Sphinx text builder underlines every heading with one character per level:
"*" for the page title, "=" for sections, "-" for sub-sections, and so on.
"""
import re

HEADING_LEVELS = {"*": 1, "=": 2, "-": 3, "~": 4, '"': 5, "+": 6, "`": 7}
UNDERLINE = re.compile(r"^([*=\-~\"+`])\1+$")


def find_headings(lines: list[str]) -> list[tuple[int, int, str]]:
    """Return (title_line_index, level, title) for every underlined heading.

    A heading is a non-indented line, preceded by a blank line (or the file start),
    followed by an underline of exactly the same length. Lone "====" separators are ignored.
    """
    headings = []
    for i in range(1, len(lines)):
        match = UNDERLINE.match(lines[i])
        title = lines[i - 1]
        if not match or not title.strip() or title[0].isspace():
            continue
        if len(title) != len(lines[i]) or (i >= 2 and lines[i - 2].strip()):
            continue
        headings.append((i - 1, HEADING_LEVELS[match.group(1)], title.strip()))
    return headings


def clean_text(lines: list[str]) -> str:
    """Drop image placeholders and collapse runs of blank lines."""
    kept = [line.rstrip() for line in lines if line.strip() != "[image]"]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip()
