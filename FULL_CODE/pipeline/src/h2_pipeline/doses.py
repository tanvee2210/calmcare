"""doses.py - High-precision dosage parser supporting units, commas, bare numbers, split doses, tapers, and inhalers."""
import re
from typing import Optional, List

# Split insulin doses like 14-0-8 U, 16-0-8 units, 6-4-6 U
SPLIT_INSULIN_RE = re.compile(
    r"\b(\d{1,2})\s*-\s*(\d{1,2})\s*-\s*(\d{1,2})\s*(?:units?|u|IU)?\b",
    re.I
)

# Textual split dose: e.g. "12 units before breakfast, 6 units before dinner"
TEXT_SPLIT_DOSE_RE = re.compile(
    r"(\d{1,2})\s*(?:units?|u|IU).*?(?:and|,).*?(\d{1,2})\s*(?:units?|u|IU)",
    re.I
)

# Explicit unit regex with comma support (e.g. 60,000 IU or 60000 IU, 10 U, 20 units)
DOSE_UNIT_RE = re.compile(
    r"\b(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(mg|mcg|micrograms?|g|grams?|ml|mL|iu|IU|units?|u|puffs?|drops?|tablets?|tabs?|sachets?)\b",
    re.I
)

# Taper detection: e.g. 40 mg ... then 30 mg ... then 20 mg ... then 10 mg
TAPER_4_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:mg|mcg|units?|u)?\b.*?\bthen\b\s*(\d+(?:\.\d+)?)\s*(?:mg|mcg|units?|u)?\b.*?\bthen\b\s*(\d+(?:\.\d+)?)\s*(?:mg|mcg|units?|u)?\b.*?\bthen\b\s*(\d+(?:\.\d+)?)\s*(?:mg|mcg|units?|u)?\b",
    re.I
)
TAPER_3_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:mg|mcg|units?|u)?\b.*?\bthen\b\s*(\d+(?:\.\d+)?)\s*(?:mg|mcg|units?|u)?\b.*?\bthen\b\s*(\d+(?:\.\d+)?)\s*(?:mg|mcg|units?|u)?\b",
    re.I
)

def is_half_dose(line: str) -> bool:
    """Checks if 'half' or '½' is prescribing a half tablet dose rather than '½ hr before food'."""
    if re.search(r"\b(?:1/2|½|half)\s*(?:tab(?:let)?|pill)\b", line, re.I):
        return True
    if re.search(r"\(\s*(?:1/2|½)\s*-\s*0\s*-\s*0\s*\)|\(\s*0\s*-\s*0\s*-\s*(?:1/2|½)\s*\)", line):
        return True
    return False

def extract_dose(line: str, generic_hint: Optional[str] = None) -> str:
    # 1. Taper detection (e.g. Prednisolone/Omnacortil taper)
    m4 = TAPER_4_RE.search(line)
    if m4:
        d1, d2, d3, d4 = m4.group(1), m4.group(2), m4.group(3), m4.group(4)
        return f"{d1} mg ; {d2} mg ; {d3} mg ; {d4} mg"

    m3 = TAPER_3_RE.search(line)
    if m3:
        d1, d2, d3 = m3.group(1), m3.group(2), m3.group(3)
        return f"{d1} mg ; {d2} mg ; {d3} mg"

    # 2. Insulin split dose
    if generic_hint and "insulin" in generic_hint:
        # A. 14-0-8 or 6-4-6
        m_ins = SPLIT_INSULIN_RE.search(line)
        if m_ins:
            d1, d2, d3 = m_ins.group(1), m_ins.group(2), m_ins.group(3)
            non_zeros = [x for x in (d1, d2, d3) if int(x) > 0]
            if len(non_zeros) >= 2:
                return " ; ".join(f"{x} units" for x in non_zeros)
            elif len(non_zeros) == 1:
                return f"{non_zeros[0]} units"

        # B. "12 units before breakfast, 6 units before dinner"
        m_txt = TEXT_SPLIT_DOSE_RE.search(line)
        if m_txt:
            v1, v2 = m_txt.group(1), m_txt.group(2)
            return f"{v1} units ; {v2} units"

    # 3. Inhalers (puffs)
    m_puff = re.search(r"\b(\d+)\s*puffs?\b", line, re.I)
    if m_puff:
        return f"{m_puff.group(1)} puffs"

    # 4. Explicit units (mg, mcg, IU, units, etc.)
    all_unit_matches = list(DOSE_UNIT_RE.finditer(line))
    if all_unit_matches:
        if len(all_unit_matches) >= 2 and any(k in line.lower() for k in ("folic", "iron", "+")):
            p1 = f"{all_unit_matches[0].group(1).replace(',', '')} {all_unit_matches[0].group(2)}"
            p2 = f"{all_unit_matches[1].group(1).replace(',', '')} {all_unit_matches[1].group(2)}"
            if is_half_dose(line):
                return f"{p1} ; {p2} ; 0.5 tablet"
            return f"{p1} ; {p2}"

        m = all_unit_matches[0]
        val = m.group(1).replace(",", "")
        unit = m.group(2).lower()
        if unit in ("u", "iu"):
            unit = "units" if "unit" in unit or unit == "u" else "IU"
        elif unit in ("tab", "tabs"):
            unit = "tablets"
        elif unit in ("puff",):
            unit = "puffs"

        if is_half_dose(line):
            return f"{val} {unit} ; 0.5 tablet"

        return f"{val} {unit}"

    # 5. Bare number right after drug name, e.g. "T. Flagyl 400 TDS", "T. Thyronorm 50 OD", "T. Concor 5 OD", "T. Amaryl 1 OD"
    m_bare = re.search(r"(?:Tab|T\.|Cap|C\.)\s+[A-Za-z0-9\-+]+\s+(\d+(?:\.\d+)?)\b", line, re.I)
    if m_bare:
        num = m_bare.group(1)
        # Check if Levothyroxine / Thyronorm (default mcg)
        unit = "mcg" if (generic_hint and "thyroxine" in generic_hint) or "thyro" in line.lower() else "mg"
        if is_half_dose(line):
            return f"{num} {unit} ; 0.5 tablet"
        return f"{num} {unit}"

    # 6. Standalone half tablet without unit
    if is_half_dose(line):
        return "0.5 tablet"

    return ""
