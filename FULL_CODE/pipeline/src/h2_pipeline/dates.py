"""dates.py - Normalizes various Indian/medical date formats to ISO YYYY-MM-DD."""
import re
from datetime import date, datetime
from typing import Optional, List

MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
    "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12
}

DATE_PATTERNS = [
    # 28/04/2026, 28-04-2026, 28.04.2026
    re.compile(r"\b(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})\b"),
    # 01-May-26, 21-Apr-26, 01-May-2026
    re.compile(r"\b(\d{1,2})[-/ ]([A-Za-z]{3,9})[-/ ](\d{2,4})\b"),
    # 28th April 2026, 28 April 2026
    re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\s+(\d{4})\b", re.I),
    # April 28, 2026
    re.compile(r"\b([A-Za-z]{3,9})\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})\b", re.I),
]

def parse_iso_date(s: str) -> Optional[str]:
    s = s.strip()
    if not s:
        return None

    # Try standard DD/MM/YYYY
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            pass

    # DD-Mon-YY or DD-Mon-YYYY
    m = re.match(r"^(\d{1,2})[-/ ]([A-Za-z]{3,9})[-/ ](\d{2,4})$", s)
    if m:
        day = int(m.group(1))
        mon_str = m.group(2).lower()
        mon = MONTHS.get(mon_str[:3])
        yr = int(m.group(3))
        if yr < 100:
            yr += 2000
        if mon and 1 <= day <= 31:
            try:
                return date(yr, mon, day).isoformat()
            except ValueError:
                pass

    # DDth Month YYYY
    m = re.match(r"^(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\s+(\d{4})$", s, re.I)
    if m:
        day = int(m.group(1))
        mon = MONTHS.get(m.group(2).lower()[:3])
        yr = int(m.group(3))
        if mon and 1 <= day <= 31:
            try:
                return date(yr, mon, day).isoformat()
            except ValueError:
                pass

    return None

def extract_dates_from_text(text: str) -> List[str]:
    found_dates = []
    # 1. DD/MM/YYYY or DD-MM-YYYY
    for m in re.finditer(r"\b(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{4})\b", text):
        d_str = m.group(0)
        iso = parse_iso_date(d_str)
        if iso and iso not in found_dates:
            found_dates.append(iso)

    # 2. DD-Mon-YY
    for m in re.finditer(r"\b(\d{1,2})[-/]([A-Za-z]{3})[-/](\d{2,4})\b", text):
        d_str = m.group(0)
        iso = parse_iso_date(d_str)
        if iso and iso not in found_dates:
            found_dates.append(iso)

    # 3. DD Month YYYY
    for m in re.finditer(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]{3,9})\s+(\d{4})\b", text, re.I):
        d_str = m.group(0)
        iso = parse_iso_date(d_str)
        if iso and iso not in found_dates:
            found_dates.append(iso)

    return found_dates
