import pytest
from datetime import date
from src.api.models import PatentRecord
from src.pipeline.parse import (
    parse_search_results,
    parse_biblio_response,
    deduplicate,
    normalise_assignee,
    _extract_text,
    _parse_date,
    _extract_cpc_codes,
)


# ---------------------------------------------------------------------------
# Fixtures — synthetic EPO-shaped data
# ---------------------------------------------------------------------------

def make_pub_ref(doc_number: str, id_type: str = "epodoc") -> dict:
    return {
        "@family-id": "99999",
        "document-id": [
            {"@document-id-type": id_type, "doc-number": {"$": doc_number}},
            {"@document-id-type": "docdb", "doc-number": {"$": doc_number.lstrip("EP")}},
        ],
    }


def make_exchange_doc(
    country="EP",
    doc_number="1234567",
    kind="A1",
    title="A method for binder jetting",
    abstract_en="Novel binder jetting process.",
    assignees=None,
    inventors=None,
    cpc_codes=None,
    filing_date="20200115",
    pub_date="20210630",
) -> dict:
    assignees = assignees or ["ACME CORP"]
    inventors = inventors or ["SMITH JOHN"]
    cpc_codes = cpc_codes or ["B29C64/153"]

    applicant_list = [
        {
            "@sequence": str(i + 1),
            "@data-format": "epodoc",
            "applicant-name": {"name": {"$": name}},
        }
        for i, name in enumerate(assignees)
    ]
    inventor_list = [
        {
            "@sequence": str(i + 1),
            "@data-format": "epodoc",
            "inventor-name": {"name": {"$": name}},
        }
        for i, name in enumerate(inventors)
    ]
    classification_list = [
        {
            "classification-scheme": {"@scheme": "CPC"},
            "classification-symbol": {"$": code},
        }
        for code in cpc_codes
    ]

    return {
        "@country": country,
        "@doc-number": doc_number,
        "@kind": kind,
        "bibliographic-data": {
            "publication-reference": {
                "document-id": [
                    {
                        "@document-id-type": "epodoc",
                        "doc-number": {"$": f"{country}{doc_number}"},
                        "date": {"$": pub_date},
                    }
                ]
            },
            "application-reference": {
                "document-id": [
                    {
                        "@document-id-type": "epodoc",
                        "doc-number": {"$": f"{country}20200001"},
                        "date": {"$": filing_date},
                    }
                ]
            },
            "invention-title": [
                {"$": title, "@lang": "en"},
                {"$": "Titel auf Deutsch", "@lang": "de"},
            ],
            "abstract": [
                {"@lang": "en", "p": {"$": abstract_en}},
            ],
            "parties": {
                "applicants": {"applicant": applicant_list},
                "inventors": {"inventor": inventor_list},
            },
            "patent-classifications": {
                "patent-classification": classification_list,
            },
        },
    }


def make_biblio_response(docs: list[dict]) -> dict:
    exchange = docs[0] if len(docs) == 1 else docs
    return {
        "ops:world-patent-data": {
            "exchange-documents": {
                "exchange-document": exchange,
            }
        }
    }


# ---------------------------------------------------------------------------
# PatentRecord model tests (Phase 1 checkpoint kept here)
# ---------------------------------------------------------------------------

def test_patent_record_from_dict():
    data = {
        "patent_id": "EP1234567",
        "title": "A method for binder jetting",
        "filing_date": "2020-01-15",
        "publication_date": "2021-06-30",
        "assignees": ["ACME CORP"],
        "inventors": ["Smith, John"],
        "cpc_codes": ["B29C64/153", "B33Y10/00"],
        "abstract": "A novel binder jetting process.",
        "citation_count": 5,
    }
    record = PatentRecord(**data)
    assert record.patent_id == "EP1234567"
    assert record.filing_date == date(2020, 1, 15)
    assert record.cpc_codes == ["B29C64/153", "B33Y10/00"]


def test_patent_record_round_trips_json():
    data = {
        "patent_id": "WO2020123456",
        "title": "Additive manufacturing system",
        "filing_date": "2019-03-10",
        "publication_date": "2020-09-17",
        "assignees": ["INNOVATE LTD"],
        "inventors": ["Doe, Jane"],
        "cpc_codes": ["B33Y30/00"],
        "abstract": "An additive manufacturing system.",
        "citation_count": None,
    }
    record = PatentRecord(**data)
    restored = PatentRecord.model_validate_json(record.model_dump_json())
    assert restored == record


def test_patent_record_defaults():
    record = PatentRecord(patent_id="EP9999999", title="Minimal patent")
    assert record.assignees == []
    assert record.cpc_codes == []
    assert record.filing_date is None


# ---------------------------------------------------------------------------
# _extract_text
# ---------------------------------------------------------------------------

def test_extract_text_plain_string():
    assert _extract_text("hello") == "hello"


def test_extract_text_dict():
    assert _extract_text({"$": "patent text", "@lang": "en"}) == "patent text"


def test_extract_text_list_prefers_english():
    node = [
        {"$": "Binder-Jetting-Verfahren", "@lang": "de"},
        {"$": "Binder jetting method", "@lang": "en"},
    ]
    assert _extract_text(node) == "Binder jetting method"


def test_extract_text_list_fallback_to_first():
    node = [
        {"$": "Procédé de liaison", "@lang": "fr"},
        {"$": "Bindeverfahren", "@lang": "de"},
    ]
    assert _extract_text(node) == "Procédé de liaison"


def test_extract_text_empty():
    assert _extract_text("") == ""
    assert _extract_text(None) == ""
    assert _extract_text([]) == ""


# ---------------------------------------------------------------------------
# _parse_date
# ---------------------------------------------------------------------------

def test_parse_date_valid():
    assert _parse_date("20200115") == date(2020, 1, 15)


def test_parse_date_none():
    assert _parse_date(None) is None


def test_parse_date_empty_string():
    assert _parse_date("") is None


def test_parse_date_malformed():
    assert _parse_date("not-a-date") is None
    assert _parse_date("2020") is None


# ---------------------------------------------------------------------------
# _extract_cpc_codes
# ---------------------------------------------------------------------------

def test_extract_cpc_codes_from_symbol():
    data = {
        "patent-classification": [
            {"classification-scheme": {"@scheme": "CPC"}, "classification-symbol": {"$": "B29C64/153"}},
            {"classification-scheme": {"@scheme": "CPC"}, "classification-symbol": {"$": "B33Y10/00"}},
        ]
    }
    assert _extract_cpc_codes(data) == ["B29C64/153", "B33Y10/00"]


def test_extract_cpc_codes_skips_ipc():
    data = {
        "patent-classification": [
            {"classification-scheme": {"@scheme": "IPC"}, "classification-symbol": {"$": "B29C64/00"}},
            {"classification-scheme": {"@scheme": "CPC"}, "classification-symbol": {"$": "B33Y10/00"}},
            {"classification-scheme": {"@scheme": "CPCI"}, "classification-symbol": {"$": "B29C64/153"}},
        ]
    }
    codes = _extract_cpc_codes(data)
    assert "B33Y10/00" in codes
    assert "B29C64/153" in codes
    assert "B29C64/00" not in codes  # IPC filtered out


def test_extract_cpc_codes_built_from_parts():
    """Real EPO response has no classification-symbol — must build from parts."""
    data = {
        "patent-classification": [
            {
                "classification-scheme": {"@scheme": "CPCI"},
                "section": {"$": "B"},
                "class": {"$": "22"},
                "subclass": {"$": "F"},
                "main-group": {"$": "10"},
                "subgroup": {"$": "14"},
            }
        ]
    }
    codes = _extract_cpc_codes(data)
    assert codes == ["B22F10/14"]


def test_extract_cpc_codes_single_dict_normalised():
    data = {
        "patent-classification": {
            "classification-scheme": {"@scheme": "CPC"},
            "classification-symbol": {"$": "H01L21/027"},
        }
    }
    assert _extract_cpc_codes(data) == ["H01L21/027"]


def test_extract_cpc_codes_empty():
    assert _extract_cpc_codes({}) == []


# ---------------------------------------------------------------------------
# parse_search_results
# ---------------------------------------------------------------------------

def test_parse_search_results_multiple():
    pub_refs = [make_pub_ref("EP1000001"), make_pub_ref("EP1000002")]
    ids = parse_search_results(pub_refs)
    assert ids == ["EP1000001", "EP1000002"]


def test_parse_search_results_single():
    pub_refs = [make_pub_ref("WO2020123456")]
    ids = parse_search_results(pub_refs)
    assert ids == ["WO2020123456"]


def test_parse_search_results_prefers_epodoc():
    ref = {
        "document-id": [
            {"@document-id-type": "docdb", "country": {"$": "US"}, "doc-number": {"$": "2025375814"}, "kind": {"$": "A1"}},
            {"@document-id-type": "epodoc", "doc-number": {"$": "EP1234567"}},
        ]
    }
    ids = parse_search_results([ref])
    assert ids == ["EP1234567"]


def test_parse_search_results_builds_id_from_docdb():
    """Real EPO search returns docdb format — must build country.number.kind for docdb URL."""
    ref = {
        "@system": "ops.epo.org",
        "@family-id": "97918491",
        "document-id": {
            "@document-id-type": "docdb",
            "country": {"$": "US"},
            "doc-number": {"$": "2025375814"},
            "kind": {"$": "A1"},
        },
    }
    ids = parse_search_results([ref])
    assert ids == ["US.2025375814.A1"]


def test_parse_search_results_docdb_single_dict_normalised():
    """document-id is a dict (not list) in real EPO search responses."""
    ref = {
        "document-id": {
            "@document-id-type": "docdb",
            "country": {"$": "EP"},
            "doc-number": {"$": "1234567"},
            "kind": {"$": "B1"},
        }
    }
    ids = parse_search_results([ref])
    assert ids == ["EP.1234567.B1"]


def test_parse_search_results_empty():
    assert parse_search_results([]) == []


# ---------------------------------------------------------------------------
# parse_biblio_response
# ---------------------------------------------------------------------------

def test_parse_biblio_single_doc():
    raw = make_biblio_response([make_exchange_doc()])
    records = parse_biblio_response(raw)
    assert len(records) == 1
    r = records[0]
    assert r.patent_id == "EP1234567A1"
    assert r.title == "A method for binder jetting"
    assert r.filing_date == date(2020, 1, 15)
    assert r.publication_date == date(2021, 6, 30)
    assert "B29C64/153" in r.cpc_codes


def test_parse_biblio_multiple_docs():
    raw = make_biblio_response([
        make_exchange_doc(doc_number="1000001"),
        make_exchange_doc(doc_number="1000002"),
    ])
    records = parse_biblio_response(raw)
    assert len(records) == 2


def test_parse_biblio_assignee_normalised():
    raw = make_biblio_response([make_exchange_doc(assignees=["SIEMENS AG"])])
    records = parse_biblio_response(raw)
    assert records[0].assignees == ["SIEMENS"]


def test_parse_biblio_missing_abstract_ok():
    doc = make_exchange_doc()
    doc["bibliographic-data"].pop("abstract")
    records = parse_biblio_response(make_biblio_response([doc]))
    assert records[0].abstract == ""


def test_parse_biblio_missing_cpc_ok():
    doc = make_exchange_doc()
    doc["bibliographic-data"].pop("patent-classifications")
    records = parse_biblio_response(make_biblio_response([doc]))
    assert records[0].cpc_codes == []


def test_parse_biblio_empty_response():
    assert parse_biblio_response({}) == []


# ---------------------------------------------------------------------------
# deduplicate
# ---------------------------------------------------------------------------

def test_deduplicate_removes_duplicates():
    p1 = PatentRecord(patent_id="EP1", title="First")
    p2 = PatentRecord(patent_id="EP1", title="First duplicate")
    p3 = PatentRecord(patent_id="EP2", title="Second")
    result = deduplicate([p1, p2, p3])
    assert len(result) == 2
    assert result[0].patent_id == "EP1"
    assert result[1].patent_id == "EP2"


def test_deduplicate_keeps_order():
    patents = [PatentRecord(patent_id=f"EP{i}", title=f"Patent {i}") for i in range(5)]
    result = deduplicate(patents)
    assert [p.patent_id for p in result] == [f"EP{i}" for i in range(5)]


def test_deduplicate_no_duplicates_unchanged():
    patents = [PatentRecord(patent_id="EP1", title="A"), PatentRecord(patent_id="EP2", title="B")]
    assert deduplicate(patents) == patents


# ---------------------------------------------------------------------------
# normalise_assignee
# ---------------------------------------------------------------------------

def test_normalise_removes_ag():
    assert normalise_assignee("SIEMENS AG") == "SIEMENS"


def test_normalise_aktiengesellschaft():
    assert normalise_assignee("Siemens Aktiengesellschaft") == "SIEMENS"


def test_normalise_inc():
    assert normalise_assignee("Apple Inc.") == "APPLE"


def test_normalise_gmbh():
    assert normalise_assignee("Bosch GmbH") == "BOSCH"


def test_normalise_siemens_variants_match():
    assert normalise_assignee("SIEMENS AG") == normalise_assignee("Siemens Aktiengesellschaft")
