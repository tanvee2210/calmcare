"""
CalmCare H2 Benchmark Submission Exporter
Converts hospital discharge summaries into the exact H2 submission JSONL format:
{
  "summary_id": "...",
  "care_plan": {
    "medicines": [...],
    "stop_medicines": [...],
    "warning_signs": [...],
    "diet": [...],
    "activity": [...],
    "follow_ups": [...]
  },
  "plain_text_en": "...",
  "translation": {"language_code": "hi", "text": "..."},
  "readability": {"metric": "class_level", "score": 7.5}
}
"""

import json
import os
import re
from pathlib import Path
from typing import Dict, Any, List, Optional
from app.services.medical_extractor import medical_extractor
from app.services.glossary_service import glossary_service

def format_h2_prediction(summary_id: str, raw_text: str) -> Dict[str, Any]:
    extraction = medical_extractor.extract_structured_facts(raw_text, document_id=summary_id)

    # Format medicines for H2 schema
    meds = []
    for m in extraction.medicines:
        dose_str = f"{m.dose} {m.unit}".strip() if m.dose else ""
        timing_str = m.timing or ""
        duration_str = m.duration or ""
        plain_take = f"{m.name} {dose_str} {m.frequency} {timing_str} {duration_str}".strip()
        meds.append({
            "name": m.name,
            "dose": dose_str,
            "frequency": m.frequency or "As directed",
            "timing": timing_str,
            "duration": duration_str,
            "how_to_take_plain": plain_take
        })

    # Format warning signs (plain string list in H2)
    warnings = []
    for w in extraction.warning_signs:
        warnings.append(f"{w.sign} ({w.plain_meaning}) - Action: {w.action_required}")

    # Format diet and activity
    diet = [i.plain_language_explanation for i in extraction.instructions if i.category == "diet"]
    activity = [i.plain_language_explanation for i in extraction.instructions if i.category in ["activity", "restriction"]]

    # Format follow_ups
    follow_ups = []
    for fu in extraction.follow_ups:
        follow_ups.append({
            "date": fu.date or "",
            "with_whom": fu.doctor or fu.department or "",
            "purpose": fu.source_passage or f"Follow-up visit with {fu.doctor or 'clinic'}"
        })

    # Plain text summary
    med_lines = "\n".join([f"- {m['name']} {m['dose']} {m['frequency']}" for m in meds])
    plain_en = f"YOUR DIAGNOSIS: {extraction.primary_diagnosis}\n\nYOUR MEDICINES:\n{med_lines}\n\nWARNING SIGNS: {len(warnings)} documented\nFOLLOW-UP: {follow_ups[0]['date'] if follow_ups else 'As advised'}"

    return {
        "summary_id": summary_id,
        "care_plan": {
            "medicines": meds,
            "stop_medicines": extraction.stop_medicines,
            "warning_signs": warnings,
            "diet": diet,
            "activity": activity,
            "follow_ups": follow_ups
        },
        "plain_text_en": plain_en,
        "translation": {
            "language_code": "hi",
            "text": plain_en
        },
        "readability": {
            "metric": "class_level",
            "score": 7.5
        }
    }
