import re
import logging
from datetime import date
from src.api.models import PatentRecord

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def parse_search_results(pub_refs: list[dict]) -> list[str]:
    """
    Extract epodoc document IDs from the list of ops:publication-reference
    dicts returned by EPOClient.search().
    Returns strings like "EP1234567" or "WO2020123456".
    """
    doc_ids = []
    for ref in pub_refs:
        doc_id = _extract_epodoc_id(ref)
        if doc_id:
            doc_ids.append(doc_id)
    return doc_ids


def parse_biblio_response(raw_biblio: dict) -> list[PatentRecord]:
    """Parse a full biblio API response into a list of PatentRecord objects."""
    try:
        exchange_docs = (
            raw_biblio
            .get("ops:world-patent-data", {})
            .get("exchange-documents", {})
            .get("exchange-document", [])
        )
    except AttributeError:
        return []

    # Normalise to list (EPO returns dict for single result)
    if isinstance(exchange_docs, dict):
        exchange_docs = [exchange_docs]

    records = []
    for doc in exchange_docs:
        try:
            record = _parse_exchange_document(doc)
            if record:
                records.append(record)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Skipping patent due to parse error: %s", exc)
    return records


def deduplicate(patents: list[PatentRecord]) -> list[PatentRecord]:
    """Deduplicate by patent_id, keeping first occurrence."""
    seen: set[str] = set()
    result = []
    for p in patents:
        if p.patent_id not in seen:
            seen.add(p.patent_id)
            result.append(p)
    return result


# ---------------------------------------------------------------------------
# Assignee normalisation (Phase 7 is done here as it's tightly coupled)
# ---------------------------------------------------------------------------

_SUFFIX_PATTERNS = [
    r'\bAKTIENGESELLSCHAFT\b', r'\bAG\b', r'\bGMBH\b', r'\bINC\.?\b',
    r'\bCORP\.?\b', r'\bLTD\.?\b', r'\bLIMITED\b', r'\bCO\.?\b',
    r'\bSA\b', r'\bNV\b', r'\bBV\b', r'\bSRL\b', r'\bLLC\b',
    r'\bPLC\b', r'\bOY\b', r'\bAB\b', r'\bAS\b', r'\bKK\b',
    r'\bS\.?A\.?S\.?\b', r'\bS\.?P\.?A\.?\b',
]

def normalise_assignee(name: str) -> str:
    """
    Basic assignee name normalisation.
    Uppercase, remove common corporate suffixes, strip punctuation,
    collapse whitespace.
    """
    name = name.upper().strip()
    for suffix in _SUFFIX_PATTERNS:
        name = re.sub(suffix, '', name)
    name = re.sub(r'[^\w\s]', ' ', name)
    name = re.sub(r'\s+', ' ', name).strip()
    return name


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _extract_doc_ref(pub_ref: dict) -> str | None:
    """
    Extract a document reference suitable for the EPO biblio URL.

    EPO search results return docdb format:
        {"@document-id-type": "docdb", "country": {"$": "US"},
         "doc-number": {"$": "2025375814"}, "kind": {"$": "A1"}}
    → docdb ref: "US.2025375814.A1"  (used with the docdb biblio endpoint)

    If epodoc format is present it takes priority:
        {"@document-id-type": "epodoc", "doc-number": {"$": "EP1234567"}}
    → epodoc ref: "EP1234567"  (historically used; still accepted)

    Handles document-id as a list or a single dict.
    """
    doc_ids = pub_ref.get("document-id", [])
    if isinstance(doc_ids, dict):
        doc_ids = [doc_ids]

    epodoc_id = None
    docdb_id = None

    for did in doc_ids:
        id_type = did.get("@document-id-type", "")
        doc_num = _extract_text(did.get("doc-number", ""))
        if not doc_num:
            continue

        if id_type == "epodoc":
            epodoc_id = doc_num
            break
        elif id_type == "docdb" and docdb_id is None:
            country = _extract_text(did.get("country", ""))
            kind = _extract_text(did.get("kind", ""))
            parts = [p for p in [country, doc_num, kind] if p]
            docdb_id = ".".join(parts)

    return epodoc_id or docdb_id


# Keep old name as alias so existing call-sites don't break
_extract_epodoc_id = _extract_doc_ref


def _parse_exchange_document(doc: dict) -> PatentRecord | None:
    """Parse a single exchange-document node into a PatentRecord."""
    biblio = doc.get("bibliographic-data", {})

    # Build patent_id from country + doc-number + kind
    country = doc.get("@country", "")
    doc_number = doc.get("@doc-number", "")
    kind = doc.get("@kind", "")
    if not doc_number:
        return None
    patent_id = f"{country}{doc_number}"
    if kind:
        patent_id = f"{patent_id}{kind}"

    title = _parse_title(biblio.get("invention-title"))
    filing_date = _parse_date_from_reference(biblio.get("application-reference"))
    publication_date = _parse_date_from_reference(biblio.get("publication-reference"))
    # abstract lives at the exchange-document level, not inside bibliographic-data
    abstract = _parse_abstract(doc.get("abstract") or biblio.get("abstract"))
    assignees = _extract_parties(biblio.get("parties", {}), "applicants", "applicant", "applicant-name")
    inventors = _extract_parties(biblio.get("parties", {}), "inventors", "inventor", "inventor-name")
    cpc_codes = _extract_cpc_codes(biblio.get("patent-classifications", {}))

    return PatentRecord(
        patent_id=patent_id,
        title=title or patent_id,
        filing_date=filing_date,
        publication_date=publication_date,
        assignees=[normalise_assignee(a) for a in assignees],
        inventors=inventors,
        cpc_codes=cpc_codes,
        abstract=abstract,
    )


def _extract_text(node: dict | str | list, key: str = "$") -> str:
    """
    EPO often returns text as:
    - a plain string
    - {"$": "the text", "@lang": "en"}
    - [{"$": "english", "@lang": "en"}, {"$": "german", "@lang": "de"}]
    Normalises all cases, preferring English.
    """
    if not node:
        return ""
    if isinstance(node, str):
        return node
    if isinstance(node, dict):
        return node.get(key, "")
    if isinstance(node, list):
        # Prefer English
        for item in node:
            if isinstance(item, dict) and item.get("@lang", "").startswith("en"):
                return item.get(key, "")
        # Fall back to first item with the key
        for item in node:
            if isinstance(item, dict) and key in item:
                return item[key]
    return ""


def _parse_date(date_str: str | None) -> date | None:
    """Parse EPO date format YYYYMMDD to a date object."""
    if not date_str:
        return None
    try:
        return date(int(date_str[:4]), int(date_str[4:6]), int(date_str[6:8]))
    except (ValueError, IndexError):
        return None


def _parse_date_from_reference(ref: dict | None) -> date | None:
    """Extract date from a publication-reference or application-reference node."""
    if not ref:
        return None
    doc_ids = ref.get("document-id", [])
    if isinstance(doc_ids, dict):
        doc_ids = [doc_ids]
    for did in doc_ids:
        date_str = _extract_text(did.get("date", ""))
        if date_str:
            return _parse_date(date_str)
    return None


def _parse_title(title_node) -> str:
    """Extract patent title, preferring English."""
    return _extract_text(title_node)


def _parse_abstract(abstract_node) -> str:
    """Extract abstract text from the abstract node."""
    if not abstract_node:
        return ""
    if isinstance(abstract_node, dict):
        abstract_node = [abstract_node]
    if isinstance(abstract_node, list):
        # Prefer English
        for item in abstract_node:
            if isinstance(item, dict) and item.get("@lang", "").startswith("en"):
                para = item.get("p", "")
                return _extract_text(para)
        # Fallback to first
        if abstract_node:
            para = abstract_node[0].get("p", "")
            return _extract_text(para)
    return ""


def _extract_cpc_codes(classification_data: dict | list) -> list[str]:
    """Extract all CPC classification codes from patent-classifications data."""
    if not classification_data:
        return []

    classifications = classification_data.get("patent-classification", [])
    if isinstance(classifications, dict):
        classifications = [classifications]

    # EPO uses "CPCI" (invention) and "CPCA" (additional) — accept all CPC* schemes
    CPC_SCHEMES = {"CPC", "CPCI", "CPCA"}

    codes = []
    seen: set[str] = set()
    for cls in classifications:
        scheme = cls.get("classification-scheme", {})
        if isinstance(scheme, dict) and scheme.get("@scheme") not in CPC_SCHEMES:
            continue
        # Try classification-symbol first (full code like "B29C64/153")
        symbol = _extract_text(cls.get("classification-symbol", ""))
        if symbol:
            code = symbol
        else:
            # Build from parts: section + class + subclass + main-group / subgroup
            section = _extract_text(cls.get("section", ""))
            cls_num = _extract_text(cls.get("class", ""))
            subclass = _extract_text(cls.get("subclass", ""))
            main_group = _extract_text(cls.get("main-group", ""))
            subgroup = _extract_text(cls.get("subgroup", ""))
            if not (section and cls_num and subclass and main_group):
                continue
            code = f"{section}{cls_num}{subclass}{main_group}"
            if subgroup:
                code = f"{code}/{subgroup}"

        if code not in seen:
            seen.add(code)
            codes.append(code)

    return codes


def _extract_parties(parties: dict, group_key: str, item_key: str, name_key: str) -> list[str]:
    """
    Extract assignee or inventor names from the parties structure.

    EPO returns each party twice: once as @data-format="epodoc" (compressed, e.g.
    "L LIVERMORE NAT SECURITY LLC [US]") and once as @data-format="original"
    (human-readable, e.g. "Lawrence Livermore National Security, LLC").
    We group by @sequence and prefer "original"; fall back to "epodoc".
    """
    group = parties.get(group_key, {})
    if not group:
        return []

    items = group.get(item_key, [])
    if isinstance(items, dict):
        items = [items]

    # Collect names per sequence, preferring "original" format
    by_seq: dict[str, dict[str, str]] = {}  # seq → {format: name}
    for item in items:
        seq = item.get("@sequence", str(len(by_seq)))
        fmt = item.get("@data-format", "")
        name_node = item.get(name_key, {})
        name = _extract_text(name_node.get("name", "")) if isinstance(name_node, dict) else _extract_text(name_node)
        if name:
            by_seq.setdefault(seq, {})[fmt] = name

    names = []
    seen: set[str] = set()
    for seq in sorted(by_seq.keys()):
        formats = by_seq[seq]
        name = formats.get("original") or formats.get("epodoc") or next(iter(formats.values()))
        if name and name not in seen:
            seen.add(name)
            names.append(name)
    return names
