"""Tests for the extraction of the documentation archive (only the subset, never outside data/raw)."""
import zipfile

import pytest

from src.ingestion import download


def make_archive(path, names):
    with zipfile.ZipFile(path, "w") as archive:
        for name in names:
            archive.writestr(name, "text")
    return path


def test_extract_keeps_only_the_subset(tmp_path, monkeypatch):
    monkeypatch.setattr(download, "RAW_DIR", tmp_path / "raw")
    zip_path = make_archive(tmp_path / "docs.zip", [
        "python-3.12-docs-text/tutorial/index.txt", "python-3.12-docs-text/library/os.txt",
        "python-3.12-docs-text/library/tkinter.txt", "python-3.12-docs-text/library/os.html", "README.txt"])
    extracted = download.extract_subset(zip_path, "3.12")
    docs_dir = (tmp_path / "raw" / "3.12" / "docs").resolve()
    assert [p.relative_to(docs_dir).as_posix() for p in extracted] == ["library/os.txt", "tutorial/index.txt"]


def test_extract_refuses_paths_that_leave_the_docs_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(download, "RAW_DIR", tmp_path / "raw")
    zip_path = make_archive(tmp_path / "evil.zip", ["python-3.12-docs-text/tutorial/../../../../escaped.txt"])
    with pytest.raises(ValueError, match="Unsafe path"):
        download.extract_subset(zip_path, "3.12")
    assert not list(tmp_path.rglob("escaped.txt"))
