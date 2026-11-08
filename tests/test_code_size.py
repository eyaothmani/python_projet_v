"""Architecture rule of the project: every source file stays short (at most 60 lines)."""
from src.config import ROOT_DIR

MAX_LINES = 60
CHECKED = ["src", "app", "scripts", "tests"]


def test_no_source_file_is_longer_than_60_lines():
    too_long = []
    for folder in CHECKED:
        for path in (ROOT_DIR / folder).rglob("*"):
            if path.suffix in {".py", ".css"}:
                lines = len(path.read_text(encoding="utf-8").splitlines())
                if lines > MAX_LINES:
                    too_long.append(f"{path.relative_to(ROOT_DIR)}: {lines} lines")
    assert not too_long, "Split these files:\n" + "\n".join(too_long)
