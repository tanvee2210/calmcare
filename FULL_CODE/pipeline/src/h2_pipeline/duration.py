"""duration.py - Extracts and standardizes prescription durations."""
import re
from typing import Optional

DUR_PATTERNS = [
    # x 5/7, x 10/7, x 2/52, x 3/12
    re.compile(r"\b(?:x\s*)?(\d+)\s*/\s*(\d+)\b", re.I),
    # x 5 days, for 5 days, 5 days
    re.compile(r"\b(?:x\s*|for\s*)?(\d+)\s*(days?|wks?|weeks?|months?|yrs?|years?)\b", re.I),
    # lifelong, life long
    re.compile(r"\b(?:lifelong|life long|indefinitely)\b", re.I),
    # till review, till next review, until next visit
    re.compile(r"\b(?:till (?:next )?review|until (?:the )?next (?:visit|review)|till review)\b", re.I),
]

def extract_duration(line: str) -> str:
    # Check lifelong
    if re.search(r"\b(?:lifelong|life long)\b", line, re.I):
        return "lifelong"

    # Check till review
    if re.search(r"\b(?:till (?:next )?review|until (?:the )?next (?:visit|review)|till review)\b", line, re.I):
        return "till next review"

    # Fraction format x 5/7 or x 2/52 or x 3/12 (exclude insulin ratios like 30/70 or 50/50 unless preceded by 'x' or 'for')
    m_frac = re.search(r"\b(?:(x|for)\s*)?(\d+)\s*/\s*(\d+)\b", line, re.I)
    if m_frac:
        has_prefix = bool(m_frac.group(1))
        num = int(m_frac.group(2))
        denom = int(m_frac.group(3))
        if denom == 7:
            return f"x {num} days"
        elif denom == 52:
            return f"x {num} weeks"
        elif denom == 12:
            return f"x {num} months"
        elif denom == 365:
            return f"x {num} years"
        elif has_prefix:
            return f"x {num}/{denom}"

    # Days/weeks/months
    m_dur = re.search(r"\b(?:x\s*|for\s*)?(\d+)\s*(days?|wks?|weeks?|months?|yrs?|years?)\b", line, re.I)
    if m_dur:
        val = m_dur.group(1)
        unit = m_dur.group(2).lower()
        if "day" in unit:
            return f"x {val} days"
        elif "wk" in unit or "week" in unit:
            return f"x {val} weeks"
        elif "month" in unit:
            return f"x {val} months"
        elif "yr" in unit or "year" in unit:
            return f"x {val} years"

    return ""
