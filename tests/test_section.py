"""Tests of the page subset filter and of the module name of a page."""
from src.ingestion.download import is_wanted
from src.ingestion.section import module_name


def test_is_wanted_keeps_only_the_subset():
    assert is_wanted("library/asyncio-task")
    assert is_wanted("tutorial/classes")
    assert is_wanted("whatsnew/3.12")
    assert not is_wanted("library/tkinter")
    assert not is_wanted("whatsnew/3.10")


def test_module_name():
    assert module_name("library/asyncio-task") == "asyncio"
    assert module_name("tutorial/classes") == "tutorial"
    assert module_name("whatsnew/3.12") == "whatsnew"
