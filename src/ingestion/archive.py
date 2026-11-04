"""Find and download the official plain-text documentation archive of a Python version."""
import re
import shutil
import urllib.request
from pathlib import Path

from src.config import DOCS_BASE_URL, RAW_DIR

ARCHIVE_LINK = re.compile(r'href="(archives/[^"]+-docs-text\.zip)"')


def find_archive_url(version: str) -> str:
    """Read the official download page of a version and return the URL of its plain-text zip."""
    page_url = f"{DOCS_BASE_URL}/{version}/download.html"
    with urllib.request.urlopen(page_url, timeout=30) as response:
        html = response.read().decode("utf-8")
    match = ARCHIVE_LINK.search(html)
    if not match:
        raise RuntimeError(
            f"No plain-text archive link found on {page_url}. "
            "Fallback: download the zip manually from that page into data/raw/<version>/docs-text.zip."
        )
    return f"{DOCS_BASE_URL}/{version}/{match.group(1)}"


def download_archive(version: str, force: bool = False) -> Path:
    """Download the zip archive of a version (skipped if it is already on disk)."""
    zip_path = RAW_DIR / version / "docs-text.zip"
    if zip_path.exists() and not force:
        return zip_path
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    url = find_archive_url(version)
    print(f"[{version}] downloading {url}")
    with urllib.request.urlopen(url, timeout=120) as response, open(zip_path, "wb") as out:
        shutil.copyfileobj(response, out)
    return zip_path
