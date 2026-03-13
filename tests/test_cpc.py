import pytest
from src.clustering.cpc import (
    truncate_to_group,
    truncate_to_subclass,
    truncate_to_class,
    truncate_to_section,
    CPC_SECTIONS,
)


# ---------------------------------------------------------------------------
# truncate_to_group
# ---------------------------------------------------------------------------

def test_truncate_group_standard():
    assert truncate_to_group("B29C64/153") == "B29C64"


def test_truncate_group_h01l():
    assert truncate_to_group("H01L21/027") == "H01L21"


def test_truncate_group_no_slash():
    assert truncate_to_group("B33Y10") == "B33Y10"


def test_truncate_group_three_digit_main():
    assert truncate_to_group("A61K31/357") == "A61K31"


def test_truncate_group_preserves_multi_digit():
    assert truncate_to_group("G06F17/00") == "G06F17"


# ---------------------------------------------------------------------------
# truncate_to_subclass
# ---------------------------------------------------------------------------

def test_truncate_subclass_standard():
    assert truncate_to_subclass("B29C64/153") == "B29C"


def test_truncate_subclass_h01l():
    assert truncate_to_subclass("H01L21/027") == "H01L"


def test_truncate_subclass_b33y():
    assert truncate_to_subclass("B33Y10/00") == "B33Y"


# ---------------------------------------------------------------------------
# truncate_to_class
# ---------------------------------------------------------------------------

def test_truncate_class_standard():
    assert truncate_to_class("B29C64/153") == "B29"


def test_truncate_class_h01():
    assert truncate_to_class("H01L21/027") == "H01"


def test_truncate_class_short_code():
    assert truncate_to_class("B2") == "B2"


# ---------------------------------------------------------------------------
# truncate_to_section
# ---------------------------------------------------------------------------

def test_truncate_section_b():
    assert truncate_to_section("B29C64/153") == "B"


def test_truncate_section_h():
    assert truncate_to_section("H01L21/027") == "H"


def test_truncate_section_empty():
    assert truncate_to_section("") == ""


# ---------------------------------------------------------------------------
# CPC_SECTIONS dictionary
# ---------------------------------------------------------------------------

def test_cpc_sections_has_all_letters():
    for letter in "ABCDEFGH":
        assert letter in CPC_SECTIONS


def test_cpc_sections_values_are_strings():
    for v in CPC_SECTIONS.values():
        assert isinstance(v, str) and len(v) > 0
