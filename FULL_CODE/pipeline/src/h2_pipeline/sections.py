"""sections.py - Robust multi-pattern section divider for discharge summaries."""
import re
from typing import Dict, List, Tuple

# Section heading keywords
DISCHARGE_MED_HEADINGS = [
    "DISCHARGE MEDICATIONS", "MEDICATIONS AT DISCHARGE", "RX ON DISCHARGE",
    "TREATMENT ADVISED ON DISCHARGE", "ADV ON DISCHARGE", "MEDICATIONS PRESCRIBED",
    "MEDICINE AT DISCHARGE", "DISCHARGE DRUGS", "DISCHARGE RX", "MEDICATIONS"
]

STOP_HEADINGS = [
    "MEDICINES TO BE STOPPED", "MEDICINES TO STOP", "PLEASE STOP",
    "STOP MEDICINES", "STOPPED MEDICINES", "DRUGS TO BE STOPPED"
]

WARNING_HEADINGS = [
    "RETURN TO EMERGENCY", "REVIEW SOS IF", "DANGER SIGNS", "COME BACK TO THE HOSPITAL",
    "REPORT IMMEDIATELY", "WHEN TO SEEK IMMEDIATE MEDICAL ATTENTION", "RED FLAGS",
    "WARNING SIGNS", "EMERGENCY SYMPTOMS"
]

FOLLOWUP_HEADINGS = [
    "FOLLOW-UP", "FOLLOW UP", "REVIEW", "NEXT VISIT", "F/U", "APPOINTMENT", "OPD REVIEW"
]

ADVICE_HEADINGS = [
    "ADVICE ON DISCHARGE", "INSTRUCTIONS", "GENERAL INSTRUCTIONS", "LIFESTYLE ADVICE",
    "PATIENT EDUCATION", "ADVICE", "ADV:"
]

HOSPITAL_HEADINGS = [
    "COURSE IN HOSPITAL", "HOSPITAL COURSE", "INPATIENT MANAGEMENT", "SUMMARY OF HOSPITAL STAY",
    "OPERATIVE NOTES", "PROCEDURE", "MANAGEMENT IN ICU", "TREATMENT GIVEN"
]

ALL_MAJOR_HEADINGS = (
    DISCHARGE_MED_HEADINGS + STOP_HEADINGS + WARNING_HEADINGS +
    FOLLOWUP_HEADINGS + ADVICE_HEADINGS + HOSPITAL_HEADINGS +
    ["DIAGNOSIS", "FINAL DIAGNOSIS", "INVESTIGATIONS", "CONDITION AT DISCHARGE", "STATUS AT DISCHARGE"]
)

def is_heading(line: str) -> Tuple[bool, str]:
    clean = line.strip().rstrip(":-_#* ")
    if not clean or len(clean) > 80:
        return False, ""
    # Strip leading numbered index like '1.', '10.', '9)'
    clean_stripped = re.sub(r"^\d{1,2}[\.\)]\s*", "", clean).strip()
    clean_upper = clean_stripped.upper()
    for h in ALL_MAJOR_HEADINGS:
        if clean_upper == h or clean_upper.startswith(h + " ") or clean_upper.startswith(h + ":") or clean_upper.startswith(h + " ("):
            return True, h
    return False, ""

def split_sections(text: str) -> Dict[str, List[str]]:
    lines = text.split("\n")
    sections = {
        "discharge_meds": [],
        "stop_meds": [],
        "warnings": [],
        "follow_ups": [],
        "advice": [],
        "hospital_course": [],
        "other": []
    }

    current_sec = "other"

    for line in lines:
        raw_strip = line.strip()
        matched, h_name = is_heading(line)
        if matched:
            if h_name in DISCHARGE_MED_HEADINGS:
                current_sec = "discharge_meds"
            elif h_name in STOP_HEADINGS:
                current_sec = "stop_meds"
            elif h_name in WARNING_HEADINGS:
                current_sec = "warnings"
            elif h_name in FOLLOWUP_HEADINGS:
                current_sec = "follow_ups"
            elif h_name in ADVICE_HEADINGS:
                current_sec = "advice"
            elif h_name in HOSPITAL_HEADINGS:
                current_sec = "hospital_course"
            else:
                current_sec = "other"
            continue

        # In-line stop detection inside discharge med or advice
        if current_sec in ("discharge_meds", "advice", "other"):
            if re.match(r"^\s*[-•*]?\s*(?:STOP|Stop|Discontinue)\s+(?:Tab|T\.|Cap|C\.|Inj|Syp)\b", line, re.I):
                sections["stop_meds"].append(line)
                continue

        sections[current_sec].append(line)

    return sections
