"""Download a version's documentation archive and extract only the project subset of pages."""
import shutil
import zipfile
from pathlib import Path

from src.config import DOC_SUBSET, RAW_DIR
from src.ingestion.archive import download_archive


def is_wanted(doc_path: str) -> bool:
    """Return True if a page (e.g. "library/os", without ".txt") belongs to the project subset."""
    for pattern in DOC_SUBSET:
        if pattern.endswith("/*"):
            if doc_path.startswith(pattern[:-1]):
                return True
        elif doc_path == pattern:
            return True
    return False


def extract_subset(zip_path: Path, version: str) -> list[Path]:
    """Extract the wanted .txt pages into data/raw/<version>/docs/ and return their paths."""
    docs_dir = RAW_DIR / version / "docs"
    if docs_dir.exists():
        shutil.rmtree(docs_dir)  # re-extraction replaces old files: no stale pages
    extracted = []
    with zipfile.ZipFile(zip_path) as archive:
        for name in archive.namelist():
            if not name.endswith(".txt"):
                continue
            rel_path = name.split("/", 1)[1]  # drop the "python-3.x.y-docs-text/" folder
            if not is_wanted(rel_path.removesuffix(".txt")):
                continue
            target = docs_dir / rel_path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(name))
            extracted.append(target)
    return sorted(extracted)


def download_version(version: str, force: bool = False) -> list[Path]:
    """Download (if needed) and extract the documentation subset of one version."""
    zip_path = download_archive(version, force=force)
    return extract_subset(zip_path, version)
