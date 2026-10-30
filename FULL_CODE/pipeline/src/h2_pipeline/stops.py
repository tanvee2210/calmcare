"""stops.py - Extracts discontinued/stopped medications and ensures strict separation from active medicines."""
import re
from typing import List, Set
from .drugs import clean_drug_name

STOP_LINE_PATTERNS = [
    re.compile(r"^\s*[-•*]?\s*(?:STOP|Stop|Discontinue)\s+((?:Tab|T\.|Cap|C\.|Inj|Syp)\.?[^(\n;]+)", re.I),
    re.compile(r"^\s*[-•*]?\s*(?:STOP|Stop|Discontinue)\s+([A-Za-z0-9\-+\s]{3,40}?)(?:\s*\([^)]*\)|\s*\d|\s*$)", re.I),
]

def extract_stops(stop_section_lines: List[str], full_text_lines: List[str]) -> List[str]:
    stops = []
    seen = set()

    # 1. From dedicated stop section lines
    for ln in stop_section_lines:
        clean = re.sub(r"^\s*[-•*]\s*", "", ln).strip()
        clean = re.sub(r"^\s*(?:STOP|Stop|Discontinue)\s*", "", clean, flags=re.I).strip()
        # Remove reason in brackets like "(since started on insulin)" or "(GDM - not needed)"
        clean = re.sub(r"\([^)]*\)", "", clean).strip()
        if clean and len(clean) >= 3:
            norm = clean_drug_name(clean).lower()
            if norm not in seen:
                seen.add(norm)
                stops.append(clean)

    # 2. From full text inline matches
    for ln in full_text_lines:
        m = re.match(r"^\s*[-•*]?\s*(?:STOP|Stop|Discontinue)\s+(?:Tab|T\.|Cap|C\.|Inj|Syp)?\.?\s*([A-Za-z0-9\-+\s]{3,40})", ln, re.I)
        if m:
            clean = m.group(1).strip()
            clean = re.sub(r"\([^)]*\)", "", clean).strip()
            norm = clean_drug_name(clean).lower()
            if norm and norm not in seen:
                seen.add(norm)
                stops.append(clean)

    return stops
