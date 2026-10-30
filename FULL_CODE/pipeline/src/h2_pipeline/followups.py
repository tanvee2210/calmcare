"""followups.py - Extracts follow-up appointments with strict ISO YYYY-MM-DD dates."""
import re
from typing import List, Dict
from .dates import extract_dates_from_text

def extract_followups(fu_lines: List[str]) -> List[Dict[str, str]]:
    followups = []
    seen_dates = set()

    for ln in fu_lines:
        clean = re.sub(r"^\s*[-•*]\s*", "", ln).strip()
        if not clean:
            continue
        dates = extract_dates_from_text(clean)
        for d in dates:
            if d not in seen_dates:
                seen_dates.add(d)
                # Extract OPD / department if mentioned
                with_whom = ""
                m_opd = re.search(r"([A-Za-z\s&/()]+OPD)", clean, re.I)
                if m_opd:
                    with_whom = m_opd.group(1).strip()
                followups.append({
                    "date": d,
                    "with_whom": with_whom,
                    "purpose": clean
                })

    return followups
