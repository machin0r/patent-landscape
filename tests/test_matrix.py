import pytest
from datetime import date
from src.api.models import PatentRecord
from src.clustering.matrix import (
    build_assignee_group_matrix,
    build_cooccurrence_matrix,
    get_primary_group,
    assignee_summary,
)
from src.clustering.whitespace import compute_density, classify_density


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_patent(patent_id, assignees, cpc_codes, filing_date=None):
    return PatentRecord(
        patent_id=patent_id,
        title=f"Patent {patent_id}",
        assignees=assignees,
        cpc_codes=cpc_codes,
        filing_date=filing_date,
    )


# ---------------------------------------------------------------------------
# build_assignee_group_matrix
# ---------------------------------------------------------------------------

def test_assignee_group_matrix_shape():
    patents = [
        make_patent("EP1", ["ACME"], ["B29C64/153", "B33Y10/00"]),
        make_patent("EP2", ["ACME"], ["B29C64/999"]),
        make_patent("EP3", ["GLOBO"], ["B33Y10/00"]),
    ]
    matrix = build_assignee_group_matrix(patents)
    # ACME has groups B29C64 and B33Y10; GLOBO has B33Y10
    assert set(matrix.index) == {"ACME", "GLOBO"}
    assert "B29C64" in matrix.columns
    assert "B33Y10" in matrix.columns
    assert matrix.loc["ACME", "B29C64"] == 2  # two patents in that group
    assert matrix.loc["ACME", "B33Y10"] == 1
    assert matrix.loc["GLOBO", "B33Y10"] == 1
    assert matrix.loc["GLOBO", "B29C64"] == 0


def test_assignee_group_matrix_empty():
    assert build_assignee_group_matrix([]).empty


def test_assignee_group_matrix_no_cpc():
    patents = [make_patent("EP1", ["ACME"], [])]
    assert build_assignee_group_matrix(patents).empty


# ---------------------------------------------------------------------------
# build_cooccurrence_matrix
# ---------------------------------------------------------------------------

def test_cooccurrence_matrix_is_symmetric():
    patents = [
        make_patent("EP1", ["A"], ["B29C64/153", "B33Y10/00", "H01L21/027"]),
        make_patent("EP2", ["A"], ["B29C64/153", "B33Y10/00"]),
    ]
    matrix = build_cooccurrence_matrix(patents)
    groups = list(matrix.index)
    for i in groups:
        for j in groups:
            assert matrix.loc[i, j] == matrix.loc[j, i], f"Not symmetric at ({i},{j})"


def test_cooccurrence_diagonal_is_patent_count():
    patents = [
        make_patent("EP1", ["A"], ["B29C64/153", "B33Y10/00"]),
        make_patent("EP2", ["A"], ["B29C64/999"]),  # same group B29C64
    ]
    matrix = build_cooccurrence_matrix(patents)
    assert matrix.loc["B29C64", "B29C64"] == 2
    assert matrix.loc["B33Y10", "B33Y10"] == 1


def test_cooccurrence_pair_count():
    patents = [
        make_patent("EP1", ["A"], ["B29C64/153", "B33Y10/00"]),
        make_patent("EP2", ["A"], ["B29C64/153", "B33Y10/00"]),
        make_patent("EP3", ["A"], ["B29C64/153"]),
    ]
    matrix = build_cooccurrence_matrix(patents)
    assert matrix.loc["B29C64", "B33Y10"] == 2
    assert matrix.loc["B33Y10", "B29C64"] == 2


def test_cooccurrence_no_double_count_within_patent():
    # Same group appears twice in one patent via different subgroup codes
    patents = [make_patent("EP1", ["A"], ["B29C64/153", "B29C64/999"])]
    matrix = build_cooccurrence_matrix(patents)
    # Only one group B29C64 — diagonal should be 1, no off-diagonal pairs
    assert matrix.loc["B29C64", "B29C64"] == 1
    assert matrix.shape == (1, 1)


def test_cooccurrence_empty():
    assert build_cooccurrence_matrix([]).empty


# ---------------------------------------------------------------------------
# get_primary_group
# ---------------------------------------------------------------------------

def test_get_primary_group_returns_first():
    p = make_patent("EP1", [], ["H01L21/027", "B29C64/153"])
    assert get_primary_group(p) == "H01L21"


def test_get_primary_group_none_when_no_codes():
    p = make_patent("EP1", [], [])
    assert get_primary_group(p) is None


# ---------------------------------------------------------------------------
# assignee_summary
# ---------------------------------------------------------------------------

def test_assignee_summary_counts():
    patents = [
        make_patent("EP1", ["ACME", "GLOBO"], ["B29C64/153"], filing_date=date(2020, 1, 1)),
        make_patent("EP2", ["ACME"], ["B33Y10/00"], filing_date=date(2021, 6, 1)),
    ]
    summary = assignee_summary(patents)
    acme = summary[summary["assignee"] == "ACME"].iloc[0]
    globo = summary[summary["assignee"] == "GLOBO"].iloc[0]
    assert acme["patent_count"] == 2
    assert globo["patent_count"] == 1


def test_assignee_summary_date_range():
    patents = [
        make_patent("EP1", ["ACME"], ["B29C64/153"], filing_date=date(2018, 3, 1)),
        make_patent("EP2", ["ACME"], ["B33Y10/00"], filing_date=date(2022, 11, 1)),
    ]
    summary = assignee_summary(patents)
    acme = summary[summary["assignee"] == "ACME"].iloc[0]
    assert acme["earliest_filing"] == date(2018, 3, 1)
    assert acme["latest_filing"] == date(2022, 11, 1)


def test_assignee_summary_primary_group_most_common():
    patents = [
        make_patent("EP1", ["ACME"], ["B29C64/153"]),
        make_patent("EP2", ["ACME"], ["B29C64/999"]),  # B29C64 again
        make_patent("EP3", ["ACME"], ["B33Y10/00"]),
    ]
    summary = assignee_summary(patents)
    acme = summary[summary["assignee"] == "ACME"].iloc[0]
    assert acme["primary_group"] == "B29C64"


def test_assignee_summary_empty():
    assert assignee_summary([]).empty


# ---------------------------------------------------------------------------
# compute_density
# ---------------------------------------------------------------------------

def test_compute_density_group_level():
    patents = [
        make_patent("EP1", [], ["B29C64/153", "B33Y10/00"]),
        make_patent("EP2", [], ["B29C64/999"]),  # same group as EP1's first code
    ]
    density = compute_density(patents, level="group")
    assert density["B29C64"] == 2
    assert density["B33Y10"] == 1


def test_compute_density_no_double_count_within_patent():
    # Two codes in same group within one patent — should count as 1
    patents = [make_patent("EP1", [], ["B29C64/153", "B29C64/999"])]
    density = compute_density(patents, level="group")
    assert density["B29C64"] == 1


def test_compute_density_subclass_level():
    patents = [
        make_patent("EP1", [], ["B29C64/153"]),  # subclass B29C
        make_patent("EP2", [], ["B29C10/00"]),   # also subclass B29C
    ]
    density = compute_density(patents, level="subclass")
    assert density["B29C"] == 2


def test_compute_density_section_level():
    patents = [
        make_patent("EP1", [], ["B29C64/153"]),
        make_patent("EP2", [], ["B33Y10/00"]),
        make_patent("EP3", [], ["H01L21/027"]),
    ]
    density = compute_density(patents, level="section")
    assert density["B"] == 2
    assert density["H"] == 1


def test_compute_density_empty():
    assert compute_density([], level="group") == {}


# ---------------------------------------------------------------------------
# classify_density
# ---------------------------------------------------------------------------

def test_classify_density_labels():
    counts = {"A": 10, "B": 5, "C": 1, "D": 1}
    result = classify_density(counts)
    assert result["A"] == "crowded"
    assert result["C"] in ("sparse", "moderate")


def test_classify_density_empty():
    assert classify_density({}) == {}


def test_classify_density_all_same_value():
    counts = {"A": 3, "B": 3, "C": 3}
    result = classify_density(counts)
    # All values equal — all should be crowded (>= p75 which equals the value)
    assert all(v == "crowded" for v in result.values())
