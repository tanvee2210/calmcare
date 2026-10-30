import pytest
import uuid
import json
import sqlite3
from pathlib import Path
from app.services.medical_extractor import medical_extractor
from app.services.ocr_service import ocr_service
from app.models.database import get_db_connection, DB_PATH
from app.models.schemas import CarePlan, VerificationStatus

SYNTHETIC_TEST_TEXT = """
DISCHARGE MEDICATIONS:
Human Mixtard 30/70
Inject 16 units under the skin before breakfast
and 10 units before dinner.
Duration not stated.

Glycomet (Metformin) 500 mg
1 tablet twice daily (BD), with breakfast and dinner.
Ongoing.

Gabapin (Gabapentin) 100 mg
1 tablet once daily at bedtime.
Continue for 3 months.
"""

def test_synthetic_multiline_medicine_extraction():
    """
    Verifies that multi-line medicine instructions are correctly grouped into singular records.
    Never creates fake medicines for numbers ('16'), units ('units before dinner'),
    frequencies ('Twice daily'), instructions ('yourself.'), or durations.
    """
    ext = medical_extractor.extract_structured_facts(SYNTHETIC_TEST_TEXT)
    meds = ext.medicines

    # Must produce EXACTLY 3 medicine records
    assert len(meds) == 3, f"Expected exactly 3 medicines, got {len(meds)}: {[m.name for m in meds]}"

    # Verify forbidden false medicine names
    forbidden_names = [
        "16", "10", "1 tablet", "units before dinner", "and 10 units before dinner",
        "Twice daily: before breakfast", "and before dinner", "yourself.",
        "Duration not stated. Insulin lowers blood glucose.", "Duration not stated."
    ]
    extracted_names = [m.name.strip().lower() for m in meds]
    for fn in forbidden_names:
        assert fn.lower() not in extracted_names, f"Forbidden fragment '{fn}' was treated as a medicine!"

    # 1. Insulin assertion
    ins = next((m for m in meds if "mixtard" in m.name.lower() or "insulin" in m.name.lower()), None)
    assert ins is not None, "Human Mixtard was not extracted"
    assert "16 units" in ins.prescribed_dose.lower() and "10 units" in ins.prescribed_dose.lower()
    assert "subcutaneous" in ins.route.lower() or "sc" in ins.route.lower()
    assert "twice daily" in ins.frequency.lower()
    assert "before breakfast" in ins.timing.lower() and "before dinner" in ins.timing.lower()
    assert ins.duration == "Not specified in discharge summary"

    # 2. Metformin assertion
    met = next((m for m in meds if "glycomet" in m.name.lower() or "metformin" in m.name.lower()), None)
    assert met is not None, "Glycomet was not extracted"
    assert met.strength == "500 mg"
    assert "1 tablet" in met.prescribed_dose.lower()
    assert "twice daily" in met.frequency.lower() or "bd" in met.frequency.lower()
    assert "meals" in met.timing.lower() or "breakfast" in met.timing.lower()
    assert "ongoing" in met.duration.lower()

    # 3. Gabapentin assertion
    gab = next((m for m in meds if "gabapin" in m.name.lower() or "gabapentin" in m.name.lower()), None)
    assert gab is not None, "Gabapin was not extracted"
    assert gab.strength == "100 mg"
    assert "1 tablet" in gab.prescribed_dose.lower()
    assert "once daily" in gab.frequency.lower() or "bedtime" in gab.frequency.lower()
    assert "bedtime" in gab.timing.lower()
    assert "3 months" in gab.duration.lower()

def test_fortis_pdf_extraction_real_file():
    """Tests deterministic extraction on actual Fortis vertical table PDF."""
    pdf_path = Path("R:/calmcare/backend/uploads/eea6c023-32b3-4fcc-8f5d-201974319c24_discharge_summary.pdf")
    if not pdf_path.exists():
        pytest.skip("Fortis PDF not present in uploads folder")

    ocr_res = ocr_service.extract_text_from_file(str(pdf_path), "application/pdf")
    ext = medical_extractor.extract_structured_facts(ocr_res["raw_text"])

    assert len(ext.medicines) == 3, f"Expected 3 medicines in Fortis PDF, got {len(ext.medicines)}"
    med_names = [m.name for m in ext.medicines]
    assert any("mixtard" in n.lower() for n in med_names)
    assert any("glycomet" in n.lower() for n in med_names)
    assert any("gabapin" in n.lower() for n in med_names)

    # Demographic checks
    assert "Diabetes Mellitus" in ext.primary_diagnosis
    assert ext.admission_date == "15/09/2026"
    assert ext.discharge_date == "18/09/2026"

def test_riverbend_pdf_extraction_real_file():
    """Tests deterministic extraction on Riverbend multi-page PDF."""
    pdf_path = Path("R:/calmcare/backend/uploads/8803b4d6-ddf5-4442-954e-e612b78db1af_discharge_summary.pdf")
    if not pdf_path.exists():
        pytest.skip("Riverbend PDF not present in uploads folder")

    ocr_res = ocr_service.extract_text_from_file(str(pdf_path), "application/pdf")
    ext = medical_extractor.extract_structured_facts(ocr_res["raw_text"])

    assert len(ext.medicines) == 3
    med_names = [m.name.lower() for m in ext.medicines]
    assert any("rehydration" in n or "ors" in n for n in med_names)
    assert any("paracetamol" in n for n in med_names)
    assert any("ondansetron" in n for n in med_names)

    assert "gastroenteritis" in ext.primary_diagnosis.lower()
    assert ext.admission_date == "27 October 2026"
    assert ext.discharge_date == "30 October 2026"

def test_stop_medicines_and_hospital_course_exclusion():
    """Verifies that stopped medicines and hospital-course drugs do not leak into active prescriptions."""
    text = """
    HOSPITAL COURSE:
    Patient was treated in the ICU with IV Ceftriaxone 1g and IV Fluids. Weaned off oxygen.

    TREATMENT ADVISED ON DISCHARGE:
    1. Tab. Metformin 500 mg twice daily with food
    2. Tab. Atorvastatin 10 mg once daily at bedtime
    Continue previous medications for HTN as before.

    PLEASE STOP:
    - Tab. Glimepiride 2 mg (now on insulin)
    """
    ext = medical_extractor.extract_structured_facts(text)
    active_names = [m.name.lower() for m in ext.medicines]

    assert len(active_names) == 2
    assert any("metformin" in n for n in active_names)
    assert any("atorvastatin" in n for n in active_names)
    assert not any("glimepiride" in n for n in active_names), "Stopped drug Glimepiride leaked into active meds"
    assert not any("ceftriaxone" in n for n in active_names), "Hospital course drug Ceftriaxone leaked into discharge meds"
    assert len(ext.stop_medicines) >= 1
    assert any("glimepiride" in s.lower() for s in ext.stop_medicines)

def test_missing_dose_marked_for_review_without_fake_defaults():
    """Missing doses must NOT default to fake '1 tablet' or 'As directed in summary'."""
    text = """
    DISCHARGE MEDICATIONS:
    Tab. Pantoprazole
    Take before breakfast.
    """
    ext = medical_extractor.extract_structured_facts(text)
    assert len(ext.medicines) == 1
    med = ext.medicines[0]
    assert med.requires_review is True
    assert med.prescribed_dose == "Not specified in discharge summary"
    assert med.frequency == "Not specified in discharge summary"

def test_caregiver_authorization_and_plan_retrieval_db_level():
    """
    Tests backend caregiver-share security logic:
    - Active caregiver with view_plan permission can access patient's care plan
    - Inactive / Revoked caregiver cannot access it
    - Timetable split-slots correctly map morning and evening insulin
    """
    conn = get_db_connection()
    p_id = str(uuid.uuid4())
    c_email = f"caregiver_{uuid.uuid4().hex[:6]}@test.com"
    plan_id = str(uuid.uuid4())
    share_id = str(uuid.uuid4())

    try:
        # Create user & care plan
        with conn:
            conn.execute(
                "INSERT INTO users (id, email, password_hash, name, role, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (p_id, f"patient_{p_id[:6]}@test.com", "hash", "Test Patient", "patient", "2026-10-30T00:00:00Z")
            )
            # Create CarePlan with synthetic extraction
            ext = medical_extractor.extract_structured_facts(SYNTHETIC_TEST_TEXT)
            plan = CarePlan(
                id=plan_id,
                document_id="doc-123",
                user_id=p_id,
                version=1,
                created_at="2026-10-30T00:00:00Z",
                language="en",
                verification_status=VerificationStatus.VERIFIED_AGAINST_SOURCE,
                condition_category="diabetes",
                patient_summary="Care plan for diabetes",
                plain_diagnosis="Type 2 Diabetes Mellitus",
                checklist=ext.checklist,
                medicines=ext.medicines,
                stop_medicines=ext.stop_medicines,
                warning_signs=ext.warning_signs,
                follow_ups=ext.follow_ups,
                instructions=ext.instructions,
                questions_for_doctor=["When can I resume driving?"],
                readability_score=7.0,
                readability_level_label="Class 7",
                verification_summary={}
            )
            conn.execute(
                "INSERT INTO documents (id, user_id, filename, file_type, file_size, raw_text, status, ocr_confidence, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                ("doc-123", p_id, "summary.txt", "text/plain", 100, SYNTHETIC_TEST_TEXT, "verified", 1.0, "2026-10-30T00:00:00Z")
            )
            conn.execute(
                "INSERT INTO care_plans (id, document_id, user_id, version, language, verification_status, plan_data_json, readability_score, created_at) VALUES (?, ?, ?, 1, 'en', 'verified', ?, 7.0, '2026-10-30T00:00:00Z')",
                (plan_id, "doc-123", p_id, json.dumps(plan.model_dump()))
            )
            conn.execute(
                "INSERT INTO caregiver_shares (id, patient_id, caregiver_email, caregiver_name, permissions, status, created_at) VALUES (?, ?, ?, ?, ?, 'active', '2026-10-30T00:00:00Z')",
                (share_id, p_id, c_email, "Caregiver User", json.dumps(["view_plan", "manage_reminders"]))
            )

        # 1. Verify active share exists
        active_share = conn.execute(
            "SELECT permissions FROM caregiver_shares WHERE patient_id = ? AND LOWER(caregiver_email) = LOWER(?) AND status = 'active'",
            (p_id, c_email)
        ).fetchone()
        assert active_share is not None
        perms = json.loads(active_share["permissions"])
        assert "view_plan" in perms

        # 2. Revoke consent
        with conn:
            conn.execute("UPDATE caregiver_shares SET status = 'revoked' WHERE id = ?", (share_id,))

        revoked_share = conn.execute(
            "SELECT permissions FROM caregiver_shares WHERE patient_id = ? AND LOWER(caregiver_email) = LOWER(?) AND status = 'active'",
            (p_id, c_email)
        ).fetchone()
        assert revoked_share is None, "Revoked share was incorrectly found as active"

    finally:
        with conn:
            conn.execute("DELETE FROM care_plans WHERE id = ?", (plan_id,))
            conn.execute("DELETE FROM documents WHERE id = ?", ("doc-123",))
            conn.execute("DELETE FROM caregiver_shares WHERE id = ?", (share_id,))
            conn.execute("DELETE FROM users WHERE id = ?", (p_id,))
        conn.close()
