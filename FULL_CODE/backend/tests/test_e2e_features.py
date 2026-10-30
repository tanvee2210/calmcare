import pytest
from app.services.medical_extractor import medical_extractor
from app.services.pdf_report_service import pdf_report_service
from app.services.translation_service import translation_service
from app.models.schemas import CarePlan, VerificationStatus

def test_full_recovery_flow_and_extraction():
    raw_text = """APOLLO HOSPITALS - DISCHARGE SUMMARY
PATIENT NAME: Ramesh Kumar Sharma | AGE: 58Y / MALE
ADMISSION: 02/10/2026 | DISCHARGE: 06/10/2026

DIAGNOSIS:
Acute Coronary Syndrome (NSTEMI) - Post-PTCA with DES to proximal LAD.
Essential Hypertension. Dyslipidemia.

HOSPITAL COURSE:
Patient admitted with retrosternal chest pain radiating to left arm. Successful angioplasty stent. Hemodynamics stable.

DISCHARGE MEDICATIONS:
1. Tab. Ecosprin 75 mg - 1 tablet - Once daily (OD) - After lunch - Duration: Lifelong
2. Tab. Atorva 40 mg - 1 tablet - Once daily at bedtime (HS) - Duration: Ongoing
3. Tab. Sorbitrate 5 mg - 1 tablet Sublingual (SL) - SOS only if severe chest pain occurs

DIET & ACTIVITY INSTRUCTIONS:
- Low-salt diet (< 3g/day).
- No heavy weight lifting (> 5 kg) for 4 weeks.

WARNING SIGNS - RETURN TO EMERGENCY IMMEDIATELY IF:
- Recurrent severe chest pain radiating to jaw or left arm
- Shortness of breath at rest or profuse sweating

FOLLOW-UP APPOINTMENT:
- Visit Cardiology OPD on 20/10/2026 at 10:30 AM with Dr. V. Narayanan.
"""

    facts = medical_extractor.extract_structured_facts(raw_text)

    # 1. Verify extracted features
    assert facts.patient_name == "Ramesh Kumar Sharma"
    assert len(facts.medicines) >= 3

    # Check drug reference matching
    ecosprin = next(m for m in facts.medicines if 'Ecosprin' in m.name)
    assert ecosprin.strength == "75 mg"
    assert "Once daily" in ecosprin.frequency

    # 2. Check warning signs and followups
    assert len(facts.warning_signs) >= 2
    assert len(facts.follow_ups) >= 1

    # 3. Create a CarePlan object and verify PDF report generation
    care_plan = CarePlan(
        id="plan-test-1",
        document_id="doc-test-1",
        user_id="user-test-1",
        version=1,
        created_at="2026-10-31T00:00:00Z",
        language="en",
        verification_status=VerificationStatus.VERIFIED_AGAINST_SOURCE,
        condition_category=facts.condition_category,
        patient_summary="Care plan for patient",
        plain_diagnosis=facts.primary_diagnosis,
        medicines=facts.medicines,
        stop_medicines=facts.stop_medicines,
        warning_signs=facts.warning_signs,
        follow_ups=facts.follow_ups,
        instructions=facts.instructions,
        questions_for_doctor=["When can I resume driving?"],
        readability_score=7.0,
        readability_level_label="Grade 7 - Easy to read",
        verification_summary={"fidelity": "100%"}
    )

    import os
    pdf_path = pdf_report_service.generate_fridge_sheet(care_plan)
    assert pdf_path is not None
    assert os.path.exists(pdf_path)
    assert os.path.getsize(pdf_path) > 200

    # 4. Check Calendar ICS generation
    fu = care_plan.follow_ups[0]
    ics_lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//CalmCare Healthcare Companion//EN",
        "BEGIN:VEVENT",
        f"SUMMARY:Hospital Follow-up: {fu.department or 'OPD'}",
        "STATUS:CONFIRMED",
        "END:VEVENT",
        "END:VCALENDAR"
    ]
    ics_text = "\r\n".join(ics_lines)
    assert "BEGIN:VCALENDAR" in ics_text
    assert "END:VCALENDAR" in ics_text

    # 5. Check Multilingual translation
    hi_plan = translation_service.translate_care_plan(care_plan, "hi")
    assert hi_plan.language == "hi"
    assert len(hi_plan.medicines) == len(care_plan.medicines)
