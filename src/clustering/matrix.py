import pandas as pd
from collections import Counter
from itertools import combinations
from src.api.models import PatentRecord
from src.clustering.cpc import truncate_to_group


def build_assignee_group_matrix(patents: list[PatentRecord]) -> pd.DataFrame:
    """
    Rows = assignees, Columns = CPC groups, Values = patent count.
    """
    rows = []
    for patent in patents:
        groups = list(set(truncate_to_group(c) for c in patent.cpc_codes))
        for assignee in patent.assignees:
            for group in groups:
                rows.append({"assignee": assignee, "cpc_group": group})

    if not rows:
        return pd.DataFrame()

    df = pd.DataFrame(rows)
    return df.groupby(["assignee", "cpc_group"]).size().unstack(fill_value=0)


def build_cooccurrence_matrix(patents: list[PatentRecord]) -> pd.DataFrame:
    """
    Symmetric matrix of CPC group co-occurrence.
    Cell (i,j) = number of patents containing both group i and group j.
    Diagonal = count of patents containing that group.
    """
    pair_counts: Counter = Counter()
    group_counts: Counter = Counter()

    for patent in patents:
        groups = list(set(truncate_to_group(c) for c in patent.cpc_codes))
        for g in groups:
            group_counts[g] += 1
        for a, b in combinations(sorted(groups), 2):
            pair_counts[(a, b)] += 1

    all_groups = sorted(group_counts.keys())
    matrix = pd.DataFrame(0, index=all_groups, columns=all_groups)

    for (a, b), count in pair_counts.items():
        matrix.loc[a, b] = count
        matrix.loc[b, a] = count

    for g, count in group_counts.items():
        matrix.loc[g, g] = count

    return matrix


def get_primary_group(patent: PatentRecord) -> str | None:
    """Return the CPC group of the first CPC code (most prominent by convention)."""
    if not patent.cpc_codes:
        return None
    return truncate_to_group(patent.cpc_codes[0])


def assignee_summary(patents: list[PatentRecord]) -> pd.DataFrame:
    """
    Per-assignee summary: total patents, primary CPC group, date range.
    Used for the bubble chart.
    """
    assignee_patents: dict[str, list[PatentRecord]] = {}
    for p in patents:
        for a in p.assignees:
            assignee_patents.setdefault(a, []).append(p)

    rows = []
    for assignee, pats in assignee_patents.items():
        groups: Counter = Counter()
        for p in pats:
            for c in p.cpc_codes:
                groups[truncate_to_group(c)] += 1

        primary_group = groups.most_common(1)[0][0] if groups else "Unknown"
        filing_dates = [p.filing_date for p in pats if p.filing_date]

        rows.append({
            "assignee": assignee,
            "patent_count": len(pats),
            "primary_group": primary_group,
            "top_groups": [g for g, _ in groups.most_common(5)],
            "earliest_filing": min(filing_dates) if filing_dates else None,
            "latest_filing": max(filing_dates) if filing_dates else None,
        })

    return pd.DataFrame(rows)
