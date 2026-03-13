from collections import Counter
from src.api.models import PatentRecord
from src.clustering.cpc import truncate_to_group, truncate_to_subclass


def compute_density(patents: list[PatentRecord], level: str = "group") -> dict[str, int]:
    """
    Count patents per CPC code at the specified level.
    Each patent is counted at most once per code at the given level
    (no double-counting within a single patent).
    level: 'section', 'class', 'subclass', or 'group'
    """
    truncate_fn = {
        "section": lambda c: c[0],
        "class": lambda c: c[:3],
        "subclass": truncate_to_subclass,
        "group": truncate_to_group,
    }[level]

    counter: Counter = Counter()
    for p in patents:
        seen: set[str] = set()
        for code in p.cpc_codes:
            truncated = truncate_fn(code)
            if truncated not in seen:
                counter[truncated] += 1
                seen.add(truncated)
    return dict(counter)


def classify_density(counts: dict[str, int]) -> dict[str, str]:
    """
    Classify each code as 'crowded', 'moderate', or 'sparse'
    using percentile-based thresholds from the dataset.
    """
    if not counts:
        return {}

    values = sorted(counts.values())
    n = len(values)
    p75 = values[int(n * 0.75)]
    p25 = values[int(n * 0.25)]

    result = {}
    for code, count in counts.items():
        if count >= p75:
            result[code] = "crowded"
        elif count >= p25:
            result[code] = "moderate"
        else:
            result[code] = "sparse"
    return result
