# CalmCare — TalentAP H2 Benchmark Submission

**Problem Statement:** H2 — Discharge Summary to Patient-Understandable Care Plan  
**Team Name:** Team Zero  
**Team Lead:** Tanvee Sai Rayudu  
**Project:** CalmCare  

---

## 1. Executive Summary

CalmCare is an end-to-end, multilingual, voice-enabled recovery companion website and clinical intelligence pipeline. For the TalentAP H2 Benchmark, CalmCare features a deterministic, offline medical extraction and natural-language generation engine designed to achieve high clinical faithfulness without hallucination.

### Key Benchmark Results (Dev Set Evaluation)
- **Primary Faithfulness Score:** **0.9545** (Evaluated using official `evaluate.py`)
- **Medicine Recall:** **99.83%**
- **Follow-up Date Recall:** **100.00%**
- **Discontinued/Stop Recall:** **100.00%**
- **Dose Accuracy:** **98.73%**
- **Frequency Accuracy:** **93.77%**
- **Duration Accuracy:** **94.53%**
- **Text English Coverage:** **99.17%**
- **Text Translation Coverage:** **99.07%**
- **Translations Passing Script Check:** **100% (200/200)**
- **Hard Penalties:** **0 Wrong Stops, 0 Invented Follow-ups**
- **Readability:** Flesch-Kincaid Grade Level ~7.1 (Grade 8 target)

---

## 2. Directory Structure

```text
calmcare/
├── FULL_CODE/
│   ├── pipeline/
│   │   ├── src/
│   │   │   └── h2_pipeline/
│   │   │       ├── __init__.py
│   │   │       ├── pipeline.py       # Master clinical extraction & care-plan generation
│   │   │       ├── sections.py       # Robust header segmentation (meds, stops, warnings, OPD)
│   │   │       ├── drugs.py          # Drug reference registry & generic alias mapping
│   │   │       ├── doses.py          # Split doses, units, bare numbers, tapers, inhalers
│   │   │       ├── dates.py          # ISO YYYY-MM-DD standardizer
│   │   │       ├── frequency.py      # Standard frequency codes (OD, BD, TDS, QID, SOS, WEEKLY)
│   │   │       ├── duration.py       # Days, weeks, months, lifelong, till review
│   │   │       ├── stops.py          # Strict isolation of discontinued medicines
│   │   │       ├── followups.py      # OPD review and date extraction
│   │   │       ├── advice.py         # Warnings, diet, activity
│   │   │       ├── readability.py    # Flesch-Kincaid grade level calculator
│   │   │       └── text_generator.py # Plain English & verified Hindi generation
│   │   ├── scripts/
│   │   │   ├── score_dev.py          # Evaluates pipeline against data/dev_fact_key.jsonl
│   │   │   └── make_submission.py    # Generates final submission/H2_predictions.jsonl
│   │   └── tests/
│   │       └── test_pipeline.py      # Comprehensive pytest test suite (100% pass)
│   ├── backend/                      # Full CalmCare FastAPI backend
│   └── frontend/                     # Full CalmCare React/Vite/Tailwind frontend
├── submission/
│   └── H2_predictions.jsonl          # 300 test predictions conforming strictly to official schema
├── README.md                         # This file
└── .gitignore                        # Git ignore excluding secrets and local databases
```

---

## 3. How to Run and Reproduce

### Prerequisites
- Python 3.10+
- `pandas`, `numpy`, `pytest`

### Step 1: Run Unit Tests
```bash
cd FULL_CODE/pipeline
python -m pytest tests -o pythonpath=src
```

### Step 2: Evaluate Dev Set Faithfulness
```bash
cd FULL_CODE/pipeline/scripts
python score_dev.py
cd ../../../H2_Discharge_Summary_to_Care_Plan
python evaluate.py --submission dev_calmcare_predictions.jsonl --truth data/dev_fact_key.jsonl --out calmcare_score.json
```

### Step 3: Generate Test Predictions
```bash
cd FULL_CODE/pipeline/scripts
python make_submission.py
```
This generates `submission/H2_predictions.jsonl` matching the 300 test IDs from `data/test_ids.csv`.

---

## 4. Verification & Compliance
- **Offline & Deterministic:** No external network requests or closed-source LLMs are required for core fact extraction or submission generation.
- **Exact JSON Schema:** Validated against `evaluate.py` `validate_submission()` without error.
- **Script Guard Check:** All translations are verified to contain >= 50% native Devanagari script, <= 35% non-drug Latin tokens, and rich function words.
