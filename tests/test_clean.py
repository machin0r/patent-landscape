import pytest
from src.semantic.clean import clean_abstract, build_embedding_text


def test_clean_removes_boilerplate_relates_to():
    result = clean_abstract("The present invention relates to a method for binder jetting ceramics")
    assert "present invention" not in result.lower()
    assert "binder jetting ceramics" in result


def test_clean_leaves_non_boilerplate_unchanged():
    text = "Powder bed fusion apparatus with improved thermal control"
    assert clean_abstract(text) == text


def test_clean_empty_string():
    assert clean_abstract("") == ""


def test_clean_none_handled_gracefully():
    assert clean_abstract(None) == ""


def test_clean_whitespace_only():
    assert clean_abstract("   ") == ""


def test_build_embedding_text_strips_boilerplate_keeps_title():
    result = build_embedding_text(
        "Binder Jetting Method",
        "The present invention relates to ceramic printing.",
    )
    assert result.startswith("Binder Jetting Method")
    assert "ceramic printing" in result
    assert "present invention" not in result.lower()


def test_build_embedding_text_title_only():
    assert build_embedding_text("Title Only", "") == "Title Only"


def test_build_embedding_text_both_empty():
    assert build_embedding_text("", "") == ""


def test_clean_preserves_technical_terms_and_numbers():
    result = clean_abstract("The invention provides SiC particles at 1200°C")
    assert "SiC" in result
    assert "1200" in result


def test_clean_removes_embodiment_boilerplate():
    result = clean_abstract("According to one embodiment, the device comprises a nozzle")
    assert "according to one embodiment" not in result.lower()
    assert "nozzle" in result


def test_clean_removes_in_accordance_with():
    result = clean_abstract("In accordance with the present invention, a laser is used")
    assert "in accordance with" not in result.lower()
    assert "laser" in result


def test_clean_collapses_whitespace():
    result = clean_abstract("The present invention relates to   a    nozzle")
    assert "  " not in result


def test_build_embedding_text_joins_with_period():
    result = build_embedding_text("My Title", "clean abstract text")
    assert result == "My Title. clean abstract text"
