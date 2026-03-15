import re

# Boilerplate phrases that appear across thousands of patents.
# These add no semantic value and dilute embedding quality.
BOILERPLATE_PATTERNS = [
    r"the present invention (relates to|provides|discloses|concerns)",
    r"according to (one |an |the )?(embodiment|aspect|example)",
    r"in (one |an |the )?(embodiment|aspect|example)",
    r"it is (an )?object of the (present )?invention",
    r"the invention (relates to|provides|is directed to)",
    r"a method (is provided|is disclosed) (for|which|that|comprising)",
    r"an apparatus (is provided|is disclosed) (for|which|that|comprising)",
    r"a system (is provided|is disclosed) (for|which|that|comprising)",
    r"(disclosed|described) (herein|here) (is|are)",
    r"in accordance with (the|an|a) (present )?(invention|disclosure)",
    r"various (embodiments|aspects) (of the|are)",
]


def clean_abstract(text: str) -> str:
    """
    Remove patent boilerplate, normalise whitespace.
    Do NOT lowercase — MiniLM handles case fine and technical acronyms are case-sensitive.
    Do NOT remove numbers or technical terms.
    """
    if not text or not text.strip():
        return ""

    cleaned = text
    for pattern in BOILERPLATE_PATTERNS:
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)

    # Collapse whitespace
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    # Remove leading punctuation or conjunctions left by boilerplate removal
    cleaned = re.sub(r"^[\s,;.\-]+", "", cleaned).strip()

    return cleaned


def build_embedding_text(title: str, abstract: str) -> str:
    """
    Combine title + cleaned abstract for embedding.
    Title carries strong signal and should always be included.
    Returns empty string if both are empty.
    """
    clean = clean_abstract(abstract)
    parts = [p for p in [title.strip(), clean] if p]
    return ". ".join(parts)
