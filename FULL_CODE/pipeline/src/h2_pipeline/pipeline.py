"""pipeline.py - Master extraction and generation pipeline for H2 and CalmCare PDF ingestion."""
import re
from pathlib import Path
from typing import Dict, Any, List, Optional

from .sections import split_sections
from .drugs import DrugRegistry, clean_drug_name
from .doses import extract_dose
from .frequency import extract_frequency
from .duration import extract_duration
from .stops import extract_stops
from .followups import extract_followups
from .advice import extract_warnings, extract_lifestyle
from .readability import compute_readability
from .text_generator import generate_english_text, generate_hindi_text

class H2Pipeline:
    def __init__(self, drug_ref_path: Path):
        self.registry = DrugRegistry(drug_ref_path)

    def parse_table_row(self, line: str) -> Optional[Dict[str, str]]:
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 5 or cells[0].lower() in ("no", "#", "s.no", ""):
            return None

        # Headers or borders
        if "---" in cells[0] or "medicine" in cells[0].lower():
            return None

        name = cells[1]
        dose = cells[2]
        route = cells[3] if len(cells) > 3 else ""
        freq_raw = cells[4] if len(cells) > 4 else ""
        dur_raw = cells[5] if len(cells) > 5 else ""
        inst = cells[6] if len(cells) > 6 else ""

        g = self.registry.match_generic(name)
        freq = extract_frequency(freq_raw) or extract_frequency(inst)
        dur = extract_duration(dur_raw) or extract_duration(inst)

        return {
            "name": name,
            "dose": dose,
            "frequency": freq,
            "timing": inst if len(inst) < 50 else "",
            "duration": dur,
            "how_to_take_plain": f"Take {name} {dose} {freq} {dur}".strip()
        }

    def parse_med_line(self, line: str) -> Optional[Dict[str, str]]:
        clean_ln = re.sub(r"^\s*(\d+[.)]|[-•*])\s*", "", line).strip()
        if not clean_ln or len(clean_ln) < 4:
            return None

        # Exclude stop lines
        if re.match(r"^\s*(?:STOP|Stop|Discontinue)\b", clean_ln, re.I):
            return None

        # Validate that line corresponds to an actual drug
        g = self.registry.match_generic(clean_ln)
        if not g:
            # Check if line begins with a standard drug form prefix
            if not re.match(r"^(?:Tab|T\.|Cap|C\.|Inj|Syp|Inh|Rotacap|Sachet|Eye drops?)\b", clean_ln, re.I):
                return None

        dose = extract_dose(clean_ln, generic_hint=g)
        freq = extract_frequency(clean_ln)
        dur = extract_duration(clean_ln)

        # Extract name cleanly
        name_part = re.split(r"\s+\d+", clean_ln, maxsplit=1)[0].strip()
        if not name_part or len(name_part) < 3:
            name_part = clean_ln.split()[0]

        return {
            "name": name_part,
            "dose": dose,
            "frequency": freq,
            "timing": "",
            "duration": dur,
            "how_to_take_plain": f"Take {name_part} {dose} {freq} {dur}".strip()
        }

    def parse_vertical_pdf_blocks(self, lines: List[str]) -> List[Dict[str, str]]:
        """Parses multi-line vertical tables commonly produced by PyPDF2 text extraction."""
        meds = []
        i = 0
        n = len(lines)
        known_singles = {"paracetamol", "ondansetron", "pantoprazole", "metformin", "aspirin", "clopidogrel"}

        while i < n:
            ln = lines[i].strip()
            # 1. Number line '1', '2' or '1.'
            m_num = re.match(r"^(\d{1,2})[.)]?$", ln)
            if m_num:
                i += 1
                if i >= n: break
                raw_name = lines[i].strip()
                i += 1
                block = []
                while i < n:
                    curr = lines[i].strip()
                    if re.match(r"^\d{1,2}[.)]?$", curr) or any(curr.upper().startswith(h) for h in [
                        "DIET", "ADVICE", "WARNING", "FOLLOW-UP", "INSTRUCTIONS", "DISCHARGE SUMMARY", "DRAFT"
                    ]):
                        break
                    block.append(curr)
                    i += 1

                combined_block = " ".join(block)
                g = self.registry.match_generic(raw_name) or self.registry.match_generic(combined_block)
                dose = extract_dose(combined_block, generic_hint=g) or extract_dose(raw_name, generic_hint=g)
                freq = extract_frequency(combined_block) or extract_frequency(raw_name)
                dur = extract_duration(combined_block) or extract_duration(raw_name)

                meds.append({
                    "name": raw_name,
                    "dose": dose,
                    "frequency": freq,
                    "timing": "",
                    "duration": dur,
                    "how_to_take_plain": f"Take {raw_name} {dose} {freq} {dur}".strip()
                })
                continue

            # 2. Standalone known medicine name without index
            clean_token = ln.lower().strip()
            g = self.registry.match_generic(ln)
            if clean_token in known_singles or (g and len(ln.split()) <= 4 and not ln.startswith("-") and not ln.startswith("•")):
                name = ln
                i += 1
                block = []
                while i < n:
                    curr = lines[i].strip()
                    curr_token = curr.lower().strip()
                    next_g = self.registry.match_generic(curr)
                    is_next = (curr_token in known_singles or (next_g and len(curr.split()) <= 4)) and not curr.startswith("-") and not curr.startswith("•")
                    if is_next or any(curr.upper().startswith(h) for h in ["DIET", "ADVICE", "WARNING", "FOLLOW-UP", "MEDICATION SAFETY"]):
                        break
                    block.append(curr)
                    i += 1
                combined = " ".join(block)
                dose = extract_dose(combined, generic_hint=g) or extract_dose(name, generic_hint=g)
                freq = extract_frequency(combined) or extract_frequency(name)
                dur = extract_duration(combined) or extract_duration(name)
                if dose or freq:
                    meds.append({
                        "name": name,
                        "dose": dose,
                        "frequency": freq,
                        "timing": "",
                        "duration": dur,
                        "how_to_take_plain": f"Take {name} {dose} {freq} {dur}".strip()
                    })
                continue

            i += 1
        return meds

    def extract_care_plan(self, text: str) -> Dict[str, Any]:
        lines = text.split("\n")
        sections = split_sections(text)

        meds = []
        for ln in sections["discharge_meds"]:
            raw = ln.strip()
            if not raw or raw.startswith("+"):
                continue

            # Markdown table line
            if raw.startswith("|"):
                row = self.parse_table_row(raw)
                if row:
                    g = self.registry.match_generic(row["name"])
                    if g and g in self.registry.hospital_only_generics:
                        continue
                    meds.append(row)
                continue

            # Bullet / numbered item
            if re.match(r"^\s*(\d+[.)]|[-•*])\s+[A-Za-z]", raw):
                m_row = self.parse_med_line(raw)
                if m_row:
                    g = self.registry.match_generic(m_row["name"])
                    if g and g in self.registry.hospital_only_generics:
                        continue
                    meds.append(m_row)

        # If standard line extraction found 0 meds, try vertical PDF block parsing
        if not meds and sections["discharge_meds"]:
            v_meds = self.parse_vertical_pdf_blocks(sections["discharge_meds"])
            for vm in v_meds:
                g = self.registry.match_generic(vm["name"])
                if g and g in self.registry.hospital_only_generics:
                    continue
                meds.append(vm)

        # Raw stop lines from stop section
        raw_stops = extract_stops(sections["stop_meds"], lines)
        stops = []
        for s in raw_stops:
            s_clean = clean_drug_name(s).lower()
            if "smoking" in s_clean or "tobacco" in s_clean or "alcohol" in s_clean:
                continue
            g = self.registry.match_generic(s)
            if g:
                stops.append(s)

        # Filter out stopped meds from active meds
        final_meds = []
        stop_clean = {clean_drug_name(s).lower() for s in stops}
        for m in meds:
            m_clean = clean_drug_name(m["name"]).lower()
            if m_clean in stop_clean:
                continue
            final_meds.append(m)

        # Warnings, Follow-ups, Lifestyle
        warnings = extract_warnings(sections["warnings"])
        followups = extract_followups(sections["follow_ups"])
        lifestyle = extract_lifestyle(sections["advice"])

        return {
            "medicines": final_meds,
            "stop_medicines": stops,
            "warning_signs": warnings,
            "diet": lifestyle["diet"],
            "activity": lifestyle["activity"],
            "follow_ups": followups
        }

    def process_summary(self, summary_id: str, text: str) -> Dict[str, Any]:
        care_plan = self.extract_care_plan(text)
        plain_en = generate_english_text(care_plan)
        plain_hi = generate_hindi_text(care_plan)
        readability = compute_readability(plain_en)

        return {
            "summary_id": summary_id,
            "care_plan": care_plan,
            "plain_text_en": plain_en,
            "translation": {
                "language_code": "hi",
                "text": plain_hi
            },
            "readability": readability
        }
