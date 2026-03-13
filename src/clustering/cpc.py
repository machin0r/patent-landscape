import re

CPC_SECTIONS = {
    "A": "Human Necessities",
    "B": "Performing Operations; Transporting",
    "C": "Chemistry; Metallurgy",
    "D": "Textiles; Paper",
    "E": "Fixed Constructions",
    "F": "Mechanical Engineering; Lighting; Heating; Weapons; Blasting",
    "G": "Physics",
    "H": "Electricity",
}

# Human-readable labels for CPC subclasses.
# Focused on manufacturing, materials, and engineering — extend as needed.
CPC_SUBCLASS_LABELS: dict[str, str] = {
    # A — Human Necessities
    "A61K": "Pharmaceutical Preparations",
    "A61B": "Diagnosis; Surgery; Identification",
    "A61L": "Sterilisation of Materials / Medical Devices",
    # B — Performing Operations
    "B22F": "Powder Metallurgy",
    "B22D": "Casting of Metals",
    "B23K": "Welding; Soldering; Cutting",
    "B23P": "Metal Working",
    "B24B": "Grinding; Polishing",
    "B28B": "Shaping Clay or other Ceramic Compositions",
    "B29B": "Preparation/Working of Plastics",
    "B29C": "Shaping/Joining of Plastics",
    "B32B": "Layered Products",
    "B33Y": "Additive Manufacturing (General)",
    "B41J": "Typewriters; Selective Printing",
    "B81B": "Microstructural Devices (MEMS)",
    # C — Chemistry
    "C04B": "Cements; Ceramics; Refractories",
    "C08F": "Macromolecular Compounds (Vinyl)",
    "C08J": "Working-up of Polymers",
    "C08K": "Polymer Compositions (Fillers/Additives)",
    "C08L": "Compositions of Polymers",
    "C09D": "Coating Compositions; Paints; Inks",
    "C22C": "Alloys",
    "C23C": "Coating of Metals",
    "C25D": "Electrolytic Production / Coating",
    # F — Mechanical Engineering
    "F04B": "Positive-Displacement Machines for Liquids",
    "F16C": "Shafts; Flexible Shafts; Elements of Mechanisms",
    # G — Physics
    "G01N": "Investigating or Analysing Materials",
    "G01B": "Measuring Linear or Angular Dimensions",
    "G05B": "Control Systems",
    "G06F": "Electric Digital Data Processing",
    "G06T": "Image Data Processing",
    # H — Electricity
    "H01L": "Semiconductor Devices",
    "H01M": "Processes for Electric Energy (Batteries/Fuel Cells)",
    "H02K": "Dynamo-Electric Machines",
    "H05K": "Printed Circuits",
}


def get_label(code: str) -> str:
    """
    Return a human-readable label for a CPC code at any level.
    Tries subclass first, then class, then section.
    Falls back to the raw code if nothing is found.

    Examples:
        "B22F10/14"  → "Powder Metallurgy"
        "B22F10"     → "Powder Metallurgy"
        "B22F"       → "Powder Metallurgy"
        "B33Y"       → "Additive Manufacturing (General)"
        "B29C64/153" → "Shaping/Joining of Plastics"
        "XYZ"        → "XYZ"
    """
    if not code:
        return code

    # Try subclass (4-char prefix like "B22F")
    subclass = truncate_to_subclass(code)
    if subclass in CPC_SUBCLASS_LABELS:
        return CPC_SUBCLASS_LABELS[subclass]

    # Try section
    section = code[0] if code else ""
    if section in CPC_SECTIONS:
        return f"{CPC_SECTIONS[section]} [{code}]"

    return code


def label_with_code(code: str) -> str:
    """
    Return "Label (CODE)" format — useful for chart legends and hover text.
    e.g. "B22F10" → "Powder Metallurgy (B22F10)"
    """
    lbl = get_label(code)
    if lbl != code and code not in lbl:
        return f"{lbl} ({code})"
    return code


def truncate_to_group(code: str) -> str:
    """
    Truncate a full CPC code to group level.
    'B29C64/153' → 'B29C64'
    'H01L21/027' → 'H01L21'
    """
    match = re.match(r'^([A-H]\d{2}[A-Z]\d+)', code)
    return match.group(1) if match else code.split("/")[0]


def truncate_to_subclass(code: str) -> str:
    """'B29C64/153' → 'B29C'"""
    match = re.match(r'^([A-H]\d{2}[A-Z])', code)
    return match.group(1) if match else code[:4]


def truncate_to_class(code: str) -> str:
    """'B29C64/153' → 'B29'"""
    return code[:3] if len(code) >= 3 else code


def truncate_to_section(code: str) -> str:
    """'B29C64/153' → 'B'"""
    return code[0] if code else ""
