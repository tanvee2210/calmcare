"""drugs.py - Handles drug reference matching, generic mapping, and alias resolution."""
import re
from pathlib import Path
from typing import Dict, List, Set, Optional, Tuple, Union
import pandas as pd

PREFIX_RE = re.compile(r"^(?:tab(?:let)?s?\.?|t\.|cap(?:sule)?s?\.?|c\.|inj(?:ection)?\.?|syp(?:rup)?\.?|inh(?:aler)?\.?|rotacap|mdi|eye drops?|ointment|oint\.?|sachet|sl)\s*", re.I)

def clean_drug_name(name: str) -> str:
    s = name.strip()
    s = PREFIX_RE.sub("", s)
    s = PREFIX_RE.sub("", s) # twice for combined prefixes
    s = re.sub(r"\(.*?\)", " ", s) # remove parentheticals
    s = re.sub(r"\b\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml|iu|units?|u|%)\b", " ", s, flags=re.I)
    s = re.sub(r"[^a-zA-Z0-9\s+\-/]", " ", s)
    return re.sub(r"\s+", " ", s).strip()

class DrugRegistry:
    def __init__(self, drug_ref_path: Union[str, Path]):
        self.drug_ref_path = Path(drug_ref_path)
        self.generic_to_info: Dict[str, dict] = {}
        self.alias_to_generic: Dict[str, str] = {}
        self.hospital_only_generics: Set[str] = set()
        self._load()

    def _load(self):
        if not self.drug_ref_path.exists():
            return
        df = pd.read_csv(self.drug_ref_path, dtype=str).fillna("")
        for _, row in df.iterrows():
            g = row["generic_name"].strip().lower()
            is_discharge = row.get("used_at_discharge", "yes").strip().lower() == "yes"
            if not is_discharge:
                self.hospital_only_generics.add(g)

            info = {
                "generic_name": g,
                "common_brands": [b.strip() for b in row.get("common_brands", "").split(";") if b.strip()],
                "drug_class": row.get("drug_class", "").strip(),
                "plain_language_purpose": row.get("plain_language_purpose", "").strip(),
                "dose_forms": row.get("dose_forms", "").strip(),
                "used_at_discharge": is_discharge
            }
            self.generic_to_info[g] = info

            # Build alias map
            aliases = {g}
            for part in g.split(" + "):
                aliases.add(part.strip())
            for b in info["common_brands"]:
                aliases.add(b.lower())
            for a in row.get("also_known_as", "").split(";"):
                if a.strip():
                    aliases.add(a.strip().lower())

            for alias in aliases:
                norm_a = clean_drug_name(alias).lower()
                if norm_a:
                    self.alias_to_generic[norm_a] = g
                self.alias_to_generic[alias.lower()] = g

        # Extra clinical aliases for common Indian hospital discharge drugs
        extra_aliases = {
            "gabapentin": "gabapentin",
            "gabapin": "gabapentin",
            "neurontin": "gabapentin",
            "pregabalin": "pregabalin",
            "pregeb": "pregabalin",
            "lyrica": "pregabalin",
            "human mixtard": "insulin premix 30/70",
            "mixtard": "insulin premix 30/70",
            "mixtard 30/70": "insulin premix 30/70",
            "glycomet": "metformin",
            "glycomet sr": "metformin",
            "amaryl": "glimepiride",
            "ecosprin": "aspirin",
            "clopilet": "clopidogrel",
            "pan": "pantoprazole",
            "pantocid": "pantoprazole",
            "razo": "rabeprazole",
            "emset": "ondansetron",
            "ondem": "ondansetron",
            "crocin": "paracetamol",
            "calpol": "paracetamol",
            "dolo": "paracetamol",
            "dolo 650": "paracetamol",
            "ors": "oral rehydration salts",
            "electral": "oral rehydration salts",
            "augmentin": "amoxicillin + clavulanate"
        }
        for alias, g_name in extra_aliases.items():
            self.alias_to_generic[alias] = g_name
            norm_a = clean_drug_name(alias).lower()
            if norm_a:
                self.alias_to_generic[norm_a] = g_name

    def match_generic(self, text: str) -> Optional[str]:
        cleaned = clean_drug_name(text).lower()
        if cleaned in self.alias_to_generic:
            return self.alias_to_generic[cleaned]

        words = cleaned.split()
        for i in range(len(words), 0, -1):
            phrase = " ".join(words[:i])
            if phrase in self.alias_to_generic:
                return self.alias_to_generic[phrase]

        # Substring lookup
        for alias, g in sorted(self.alias_to_generic.items(), key=lambda x: len(x[0]), reverse=True):
            if len(alias) >= 4 and re.search(r"\b" + re.escape(alias) + r"\b", text, re.I):
                return g
        return None
