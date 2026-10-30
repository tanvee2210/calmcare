"""frequency.py - Normalizes prescription frequency into standard codes and plain language."""
import re
from typing import Optional, Tuple

FREQ_PATTERNS = [
    (re.compile(r"\b(?:SOS|PRN|as needed|when needed|if needed|as required|when required)\b", re.I), "SOS"),
    (re.compile(r"\b(?:once weekly|once a week|\bweekly\b|every (?:monday|tuesday|wednesday|thursday|friday|saturday|sunday))\b", re.I), "WEEKLY"),
    (re.compile(r"\b(?:QID|QDS|4 times a day|four times a day|every 6 hours?|q6h)\b", re.I), "QID"),
    (re.compile(r"\b(?:TDS|TID|3 times a day|three times a day|thrice a day|every 8 hours?|q8h)\b", re.I), "TDS"),
    (re.compile(r"\b(?:BD|BID|2 times a day|twice a day|every 12 hours?|q12h)\b", re.I), "BD"),
    (re.compile(r"\b(?:OD|QD|HS|once daily|once a day|daily|at bedtime|every night|nightly)\b", re.I), "OD"),
]

def extract_frequency(line: str) -> str:
    # 1. Pattern slot e.g. 1-0-1, 1-1-1, 1-0-0, 0-0-1
    m_slot = re.search(r"\b(\d)\s*-\s*(\d)\s*-\s*(\d)(?:\s*-\s*(\d))?\b", line)
    if m_slot:
        doses = [int(x) for x in m_slot.groups() if x is not None]
        active = sum(1 for d in doses if d > 0)
        # Check if also labeled SOS
        if re.search(r"\bSOS\b", line, re.I):
            return "SOS"
        if active == 1:
            return "OD"
        elif active == 2:
            return "BD"
        elif active == 3:
            return "TDS"
        elif active == 4:
            return "QID"

    # 2. Keywords
    for pat, code in FREQ_PATTERNS:
        if pat.search(line):
            return code

    return ""
