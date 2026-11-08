"""Tests of the section parser: headings, levels, paths and stable ids."""
from src.ingestion.parse import parse_text

SAMPLE = """\
"demo" --- A demo module
************************

Intro text of the page.

======================================================================

Basic use
=========

How to use it.

Details
-------

Some details.

Empty container
===============

Basic use
=========

Same title again.
"""


def test_headings_levels_and_paths():
    sections = parse_text(SAMPLE, "3.12", "library/demo")
    titles = [s.title for s in sections]
    # the "====" separator is not a heading and the empty container is dropped
    assert titles == ['"demo" --- A demo module', "Basic use", "Details", "Basic use"]
    details = sections[2]
    assert details.level == 3
    assert details.heading_path == ['"demo" --- A demo module', "Basic use", "Details"]
    assert details.text == "Some details."


def test_metadata_and_stable_unique_ids():
    sections = parse_text(SAMPLE, "3.12", "library/demo")
    ids = [s.section_id for s in sections]
    assert len(ids) == len(set(ids))
    assert ids[1] == "3.12/library/demo#basic-use"
    assert ids[3] == "3.12/library/demo#basic-use-2"
    assert all(s.version == "3.12" and s.module == "demo" for s in sections)
    assert sections[0].source_url == "https://docs.python.org/3.12/library/demo.html"
    # parsing the same text twice gives the same IDs (needed for updates without duplicates)
    assert ids == [s.section_id for s in parse_text(SAMPLE, "3.12", "library/demo")]
