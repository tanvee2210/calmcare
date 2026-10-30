"""test_pipeline.py - Comprehensive unit tests for deterministic H2 clinical extraction pipeline."""
import pytest
from pathlib import Path

from h2_pipeline.dates import parse_iso_date, extract_dates_from_text
from h2_pipeline.doses import extract_dose, is_half_dose
from h2_pipeline.frequency import extract_frequency
from h2_pipeline.duration import extract_duration
from h2_pipeline.stops import extract_stops
from h2_pipeline.readability import flesch_kincaid_grade_level, compute_readability
from h2_pipeline.drugs import DrugRegistry, clean_drug_name

DATA_DIR = Path(__file__).resolve().parent.parent.parent.parent / "H2_Discharge_Summary_to_Care_Plan" / "data"

def test_dates_normalization():
    assert parse_iso_date("28/04/2026") == "2026-04-28"
    assert parse_iso_date("01-May-26") == "2026-05-01"
    assert parse_iso_date("28th April 2026") == "2026-04-28"
    assert parse_iso_date("12/05/2026") == "2026-05-12"

def test_extract_dates_from_text():
    text = "Follow up on 01-May-26 in Surgery OPD and later on 28/04/2026."
    dates = extract_dates_from_text(text)
    assert "2026-05-01" in dates
    assert "2026-04-28" in dates

def test_dosage_extraction():
    assert extract_dose("T. Ceftum 500 mg BD PC x 5 days") == "500 mg"
    assert extract_dose("T. Flagyl 400 TDS after food") == "400 mg"
    assert extract_dose("T. Pan 40 OD 30 min before breakfast") == "40 mg"
    assert extract_dose("Sachet Cholecalciferol (Vit D3) 60,000 IU once weekly") == "60000 IU"
    assert extract_dose("Tab. IFA (Iron 60 mg + Folic acid 500 mcg) 1 tab") == "60 mg ; 500 mcg"

def test_inhalers_and_insulin():
    assert extract_dose("Inh. Salbutamol 2 puffs SOS") == "2 puffs"
    assert extract_dose("Inj. Huminsulin 30/70 14-0-8 U SC", generic_hint="insulin premix 30/70") == "14 units ; 8 units"

def test_half_dose_detection():
    assert is_half_dose("Tab. Spironolactone 25 mg ½ tab PO OD") is True
    assert is_half_dose("T. Pan 40 mg OD ½ hr before breakfast") is False

def test_frequency_extraction():
    assert extract_frequency("1-0-1 after food") == "BD"
    assert extract_frequency("1-0-0 on empty stomach") == "OD"
    assert extract_frequency("1-1-1") == "TDS"
    assert extract_frequency("once weekly with milk") == "WEEKLY"
    assert extract_frequency("SOS for severe pain") == "SOS"

def test_duration_extraction():
    assert extract_duration("x 5/7") == "x 5 days"
    assert extract_duration("x 2/52") == "x 2 weeks"
    assert extract_duration("x 3/12") == "x 3 months"
    assert extract_duration("lifelong") == "lifelong"
    assert extract_duration("till next review") == "till next review"

def test_readability():
    sample = "Take your medicine every day with water. If you feel sick or have fever, visit the hospital immediately."
    grade = flesch_kincaid_grade_level(sample)
    assert 2.0 <= grade <= 10.0
    res = compute_readability(sample)
    assert res["metric"] == "flesch_kincaid_grade (English plain text)"
    assert res["score"] == grade

def test_drug_registry_and_stops():
    ref_file = DATA_DIR / "drug_reference.csv"
    if ref_file.exists():
        reg = DrugRegistry(ref_file)
        assert reg.match_generic("Tab. Calpol 650") == "paracetamol"
        assert reg.match_generic("T. Pantocid 40") == "pantoprazole"
        assert reg.match_generic("Ceftriaxone IV") in reg.hospital_only_generics
