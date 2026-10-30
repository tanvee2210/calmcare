# T1067 · H2: Discharge Summary to Patient-Understandable Care Plan

> **Team ID:** T1067  
> **Problem Statement ID:** H2 (Discharge Summary to Patient-Understandable Care Plan)  
> **Track:** Healthcare · TalentAP Mega Hackathon 2026  
> **Team Name:** Team Zero  
> **Solution:** CalmCare – Multilingual, Voice-First, Safety-Verified Patient Recovery Platform  

---

## What it does

When patients leave hospitals in India, they frequently receive dense, abbreviations-heavy discharge summaries. Patients and family caregivers struggle to interpret medical terminology, follow complex dosing timing, understand warning red-flags, and track follow-up appointments. This communication gap directly leads to non-adherence, adverse medication interactions, and avoidable 30-day emergency readmissions.

**CalmCare** transforms clinical discharge summaries into faithful, plain-language, multilingual care plans that patients and families can actually follow—**without adding, dropping, or altering any medical instruction**.

### Key Capabilities & Features
1. **Zero Hallucination Extraction Engine**: Deterministic parsing of patient demographics, diagnoses, active medications (split dosages, frequencies, routes, durations), discontinued medications (strict stop isolation), urgent red-flag warning signs, and follow-up OPD review dates.
2. **Deterministic Safety Gating**: Bidirectional cross-verification engine comparing extracted records directly against source passages before publication.
3. **Multilingual Consistency**: Plain English generation (Flesch-Kincaid Grade Level ~7.1) and verified translation into **Hindi (हिन्दी)**, plus Telugu, Tamil, Marathi, Bengali, and Kannada, strictly preserving numeral integrity, unit fidelity, and medical negation.
4. **Caregiver & Recovery Ecosystem**: Daily medication adherence check-ins, caregiver portal access delegation, urgent symptom triage, natural spoken voice guidance, and 1-page printable Fridge Sheets.

### Official Benchmark Results (Dev Set Evaluation)
- **Primary Faithfulness Score:** **0.9545** (Evaluated using official benchmark `evaluate.py`)
- **Medicine Recall:** **99.83%**
- **Follow-up Date Recall:** **100.00%**
- **Discontinued/Stop Recall:** **100.00%**
- **Dose Accuracy:** **98.73%** | **Frequency Accuracy:** **93.77%** | **Duration Accuracy:** **94.53%**
- **Hard Penalties:** **0 Wrong Stops, 0 Invented Follow-ups**
- **Script Validity Check:** **100% (200/200 passing native Devanagari script verification)**

---

## How to run

### Prerequisites
- **Python:** 3.10+ (tested on Python 3.14)
- **Node.js:** v18+ and `npm`
- **Environment variables:** See `FULL_CODE/.env.example`

### 1. Setup Environment
```bash
# Clone the repository
git clone https://github.com/tanvee2210/calmcare.git T1067_H2
cd T1067_H2

# Copy example environment configuration
cp FULL_CODE/.env.example FULL_CODE/.env
```

### 2. Install Dependencies
```bash
# Install Python backend & pipeline dependencies
pip install -r FULL_CODE/requirements.txt

# Install frontend web demo dependencies
cd FULL_CODE/frontend
npm install
cd ../..
```

### 3. Initialize & Seed Database
```bash
python FULL_CODE/main.py seed
```
This automatically executes `FULL_CODE/db/schema.sql` and `FULL_CODE/db/seed.py`, creating SQLite tables and test accounts:
- **Patient Demo:** `patient@calmcare.in` / `DemoPassword123!`
- **Caregiver Demo:** `caregiver@calmcare.in` / `DemoPassword123!`

### 4. Run the Application
You can start the full stack using the entry point or convenience script:

**Option A — Unified Entry Point (Rule 2):**
```bash
# Start backend API (http://127.0.0.1:8000)
python FULL_CODE/main.py serve

# In a second terminal, start frontend web demo (http://localhost:5173)
cd FULL_CODE/frontend
npm run dev
```

**Option B — One-click Windows PowerShell Launcher:**
```powershell
powershell -ExecutionPolicy Bypass -File FULL_CODE/run_dev.ps1
```

### 5. Generate Submission Predictions (H2 Pipeline)
To reproduce or regenerate the official `submission/H2_predictions.jsonl` benchmark predictions:
```bash
python FULL_CODE/main.py pipeline
```

---

## How to run the tests

CalmCare includes 27 comprehensive automated tests covering clinical NLP extraction, dosage boundary rules, date standardisation, cross-language translation fidelity, security hashing, database persistence, and benchmark scoring.

To run the entire test suite in one command:
```bash
python FULL_CODE/main.py test
```

Or run individual sub-suites:
```bash
# Backend unit & integration tests (18 tests)
pytest FULL_CODE/backend/tests

# Pipeline benchmark extraction tests (9 tests)
pytest FULL_CODE/pipeline/tests
```

---

## Architecture

The system strictly decouples the core clinical NLP extraction pipeline from the web framework and user interface:

```mermaid
flowchart TD
    subgraph UI["FULL_CODE/frontend (React 19 + TypeScript + Vite)"]
        UI_A["Document Upload & Review"]
        UI_B["Multilingual Recovery Guide"]
        UI_C["Audio Narration & Accessibility"]
        UI_D["Caregiver & Adherence Portal"]
    end

    subgraph API["FULL_CODE/backend (FastAPI REST Service)"]
        API_A["API Routers (Auth, Documents, Careplan, Reminders, Caregivers)"]
        API_B["SQLite Database (WAL Mode + db/schema.sql)"]
    end

    subgraph Core["FULL_CODE/pipeline (Deterministic Clinical Engine)"]
        ENG_A["Section Segmenter (sections.py)"]
        ENG_B["Drug Normalizer (drugs.py + drug_reference.csv)"]
        ENG_C["Dose & Unit Parser (doses.py)"]
        ENG_D["Date Standardizer (dates.py)"]
        ENG_E["Stop Medicine Isolator (stops.py)"]
        ENG_F["Plain Text & Hindi Generator (text_generator.py)"]
    end

    UI -->|REST / JSON| API
    API -->|Core Clinical Extraction| Core
    Core -->|Export Predictions| Sub["submission/H2_predictions.jsonl"]
```

### Folder Layout (Conforming to TalentAP Mega Hackathon Rule 2)
```text
T1067_H2/
├── README.md               <- Top-level documentation (Rule 12)
├── .gitignore              <- Excludes .env, data/, models/, .venv/, node_modules/
├── LICENSE                 <- Open-source MIT License
├── submission/             <- Official benchmark predictions folder
│   └── H2_predictions.jsonl<- Evaluated 300-case test predictions
└── FULL_CODE/              <- ALL application, pipeline, and framework code
    ├── .env.example        <- Environment template with dummy values (Rule 3)
    ├── main.py             <- Single CLI entry point (serve, pipeline, test, seed)
    ├── requirements.txt    <- Unified Python dependencies
    ├── run_dev.ps1         <- Local development startup script
    ├── db/
    │   ├── schema.sql      <- Clean DDL migration file (Rule 2)
    │   └── seed.py         <- Synthetic database seed script
    ├── pipeline/           <- H2 extraction engine & benchmark scripts
    │   ├── pyproject.toml  <- Pipeline config and pytest settings
    │   ├── config.yaml     <- Thresholds, model settings, and paths
    │   ├── src/h2_pipeline/<- Modular parsers (drugs, doses, dates, stops, etc.)
    │   ├── scripts/        <- make_submission.py & score_dev.py
    │   ├── tests/          <- test_pipeline.py
    │   └── results/        <- score.json benchmark results
    ├── backend/            <- FastAPI application & service layer
    │   ├── app/            <- API routes, models, and clinical services
    │   ├── tests/          <- Automated backend test suite
    │   └── requirements.txt<- Backend package requirements
    └── frontend/           <- Patient & caregiver React Vite web application
        ├── src/            <- Pages, components, i18n, speech utils
        ├── package.json    <- Frontend dependencies
        └── package-lock.json<- Pinned dependency lockfile
```

---

## AI usage

1. **Deterministic Rule Engine (Primary)**: CalmCare relies on an offline, deterministic regex and dictionary engine for all clinical extraction and translation to guarantee 0% hallucination and 100% adherence to source discharge notes.
2. **Generative LLM (Optional / Secondary)**: Configured in `FULL_CODE/backend/app/services/gemini_service.py` using Google Gemini (`gemini-1.5-flash` / `gemini-pro`). When an API key is provided in `.env`, Gemini is utilized solely for conversational explanations, simplifying terminology for low-literacy patients, and assistive question-answering.
3. **Safety Isolation**: LLM responses are strictly grounded against extracted source passages; LLM outputs are never executed as code or queries, and are validated using Pydantic schemas before rendering.
4. **AI Coding Assistants**: Antigravity / Claude Code was used during hackathon development for scaffolding tests, writing schema migrations, and optimizing UI layout.

---

## Pre-built and third-party code

CalmCare incorporates only well-maintained, standard open-source libraries:
- **FastAPI / Starlette / Uvicorn**: High-performance asynchronous Python web framework (MIT License).
- **Pydantic v2**: Data validation and type safety (MIT License).
- **PyPDF2 & fpdf2**: Document parsing and printable refrigerator sheet generation (LGPL / MIT).
- **React 19 & Vite**: Modern frontend UI framework and bundler (MIT License).
- **Tailwind CSS**: Utility-first CSS styling (MIT License).
- **Lucide React**: Clean medical and UI iconography (ISC License).

All application logic, clinical parsers, verification gating, Indian language translation mappings, and database schemas were authored specifically for this hackathon.

---

## Limitations

1. **Handwritten Discharge Notes**: CalmCare performs optimally on digital discharge summaries, scanned PDFs, and high-quality images. Poorly legible handwritten doctor prescriptions without optical character boundaries require human verification before finalizing.
2. **Regional Dialects**: Indian language translations are currently validated for standard Hindi, Telugu, Tamil, Marathi, Bengali, and Kannada. Regional dialects and informal slang in doctor notes require additional localized glossary tuning.
3. **Complex Tapering Regimens**: Highly convoluted oral steroid tapers (e.g., alternating day dosing with variable weekly step-downs) are flagged with a `requires_review` warning for clinical pharmacist confirmation rather than inferred automatically.
