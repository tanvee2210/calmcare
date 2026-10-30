"""advice.py - Extracts warnings, diet, and activity from discharge summaries."""
import re
from typing import List, Dict

def extract_warnings(lines: List[str]) -> List[str]:
    warnings = []
    for ln in lines:
        clean = re.sub(r"^\s*[-•*]\s*", "", ln).strip()
        if clean and len(clean) >= 5:
            warnings.append(clean)
    return warnings

def extract_lifestyle(advice_lines: List[str]) -> Dict[str, List[str]]:
    diet = []
    activity = []
    current_cat = None

    for ln in advice_lines:
        clean = ln.strip()
        if not clean:
            continue
        clean_upper = clean.upper()
        if "DIET:" in clean_upper or clean_upper.startswith("DIET"):
            current_cat = "diet"
            continue
        elif "ACTIVITY:" in clean_upper or clean_upper.startswith("ACTIVITY"):
            current_cat = "activity"
            continue
        elif "WOUND" in clean_upper or "GENERAL" in clean_upper or "OTHERS" in clean_upper:
            current_cat = None
            continue

        item = re.sub(r"^\s*[-•*]\s*", "", clean).strip()
        if item and len(item) >= 5:
            if current_cat == "diet":
                diet.append(item)
            elif current_cat == "activity":
                activity.append(item)

    return {"diet": diet, "activity": activity}
