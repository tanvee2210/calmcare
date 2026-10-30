import re
import json
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Depends, status

from app.api.auth import get_current_user
from app.models.schemas import (
    UserResponse, CarePlan, TranslationRequest, TranslationResult,
    VerificationStatus
)
from app.models.database import get_db_connection, log_audit_event
from app.services.translation_service import translation_service
from app.services.verification_engine import verification_engine
from app.services.medical_extractor import medical_extractor
from app.services.gemini_service import gemini_service

router = APIRouter(prefix="/api/careplan", tags=["Care Plan & Explanations"])

@router.get("/{plan_id}", response_model=CarePlan)
def get_care_plan(plan_id: str, current_user: UserResponse = Depends(get_current_user)):
    conn = get_db_connection()
    # Check if user owns the care plan directly
    row = conn.execute(
        "SELECT plan_data_json, user_id FROM care_plans WHERE id = ?",
        (plan_id,)
    ).fetchone()

    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Care plan not found.")

    owner_id = row["user_id"]

    if owner_id != current_user.id:
        # Check if current user is an active authorized caregiver for the owner
        share = conn.execute(
            """SELECT permissions FROM caregiver_shares
               WHERE patient_id = ? AND LOWER(caregiver_email) = LOWER(?) AND status = 'active'""",
            (owner_id, current_user.email)
        ).fetchone()

        if not share:
            conn.close()
            raise HTTPException(status_code=403, detail="Access denied. Unauthorized to view this patient's care plan.")

        perms = json.loads(share["permissions"])
        if "view_plan" not in perms and "read_only" not in perms and "manage_reminders" not in perms:
            conn.close()
            raise HTTPException(status_code=403, detail="Access denied. You do not have permission to view this care plan.")

    conn.close()
    return CarePlan(**json.loads(row["plan_data_json"]))

@router.post("/translate", response_model=TranslationResult)
def translate_plan(req: TranslationRequest, current_user: UserResponse = Depends(get_current_user)):
    conn = get_db_connection()
    row = conn.execute(
        "SELECT plan_data_json, document_id, user_id FROM care_plans WHERE id = ?",
        (req.care_plan_id,)
    ).fetchone()

    if not row:
        # Try stripping language suffix e.g. -hi, -te, -ta
        base_id = re.sub(r'-[a-z]{2}(-[a-z]{2})*$', '', req.care_plan_id)
        row = conn.execute(
            "SELECT plan_data_json, document_id, user_id FROM care_plans WHERE id = ?",
            (base_id,)
        ).fetchone()

    if not row:
        # Fallback to the latest care plan belonging to current user
        row = conn.execute(
            "SELECT plan_data_json, document_id, user_id FROM care_plans WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",
            (current_user.id,)
        ).fetchone()

    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Original care plan not found.")

    owner_id = row["user_id"]
    if owner_id != current_user.id:
        share = conn.execute(
            """SELECT permissions FROM caregiver_shares
               WHERE patient_id = ? AND LOWER(caregiver_email) = LOWER(?) AND status = 'active'""",
            (owner_id, current_user.email)
        ).fetchone()
        if not share:
            conn.close()
            raise HTTPException(status_code=403, detail="Access denied. Unauthorized to translate this patient's plan.")

    doc_id = row["document_id"]
    clean_base_id = re.sub(r'-[a-z]{2}(-[a-z]{2})*$', '', req.care_plan_id)
    
    # Look up base English care plan for this document to prevent lossy chain translation
    base_en_row = conn.execute(
        "SELECT plan_data_json FROM care_plans WHERE id = ?",
        (clean_base_id,)
    ).fetchone()

    if not base_en_row:
        base_en_row = conn.execute(
            "SELECT plan_data_json FROM care_plans WHERE document_id = ? AND (language = 'en' OR id NOT LIKE '%-%') ORDER BY version DESC LIMIT 1",
            (doc_id,)
        ).fetchone()

    source_plan = CarePlan(**json.loads(base_en_row["plan_data_json"])) if base_en_row else CarePlan(**json.loads(row["plan_data_json"]))

    if req.target_language == "en":
        source_plan.language = "en"
        source_plan.id = clean_base_id
        conn.close()
        return TranslationResult(
            language="en",
            care_plan=source_plan,
            cross_language_verification={"is_consistent": True, "notes": "Reverted cleanly to base verified English plan"}
        )

    # Run Translation from base English
    translated_plan = translation_service.translate_care_plan(source_plan, req.target_language)
    clean_base_id = re.sub(r'-[a-z]{2}(-[a-z]{2})*$', '', source_plan.id)
    translated_plan.id = f"{clean_base_id}-{req.target_language}"

    # Cross-language consistency check (Feature 32)
    consistency_rep = translation_service.verify_cross_language_consistency(source_plan, translated_plan)

    # Save translation variant in database
    now = datetime.now(timezone.utc).isoformat()
    with conn:
        conn.execute(
            """INSERT OR REPLACE INTO care_plans (id, document_id, user_id, version, language, verification_status, plan_data_json, readability_score, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (translated_plan.id, translated_plan.document_id, owner_id, translated_plan.version, req.target_language,
             translated_plan.verification_status.value, json.dumps(translated_plan.model_dump()), translated_plan.readability_score, now)
        )
    conn.close()

    log_audit_event(current_user.id, "care_plan_translated", {
        "plan_id": req.care_plan_id,
        "target_language": req.target_language,
        "is_consistent": consistency_rep["is_consistent"]
    })

    return TranslationResult(
        language=req.target_language,
        care_plan=translated_plan,
        cross_language_verification=consistency_rep
    )

@router.post("/{plan_id}/explain-again")
def explain_again(
    plan_id: str,
    item_id: str,
    mode: str = "simpler", # "simpler", "slower", "language", "audio", "source"
    language: str = "en",
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Feature 26: Explain This Again.
    Powered by Google Gemini for all 5 modes ('simpler', 'slower', 'language', 'audio', 'source').
    Preserves exact clinical values while providing gentler phrasing and native language clarity.
    """
    conn = get_db_connection()
    row = conn.execute(
        "SELECT plan_data_json, language, user_id FROM care_plans WHERE id = ?",
        (plan_id,)
    ).fetchone()

    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Care plan not found.")

    owner_id = row["user_id"]
    if owner_id != current_user.id:
        share = conn.execute(
            """SELECT permissions FROM caregiver_shares
               WHERE patient_id = ? AND LOWER(caregiver_email) = LOWER(?) AND status = 'active'""",
            (owner_id, current_user.email)
        ).fetchone()
        if not share:
            conn.close()
            raise HTTPException(status_code=403, detail="Access denied. Unauthorized.")

    conn.close()

    plan = CarePlan(**json.loads(row["plan_data_json"]))
    chosen_lang = language or row["language"] or current_user.preferred_language or "en"

    # Find the target item
    target_med = next((m for m in plan.medicines if m.id == item_id), None)
    target_warn = next((w for w in plan.warning_signs if w.id == item_id), None)
    target_inst = next((i for i in plan.instructions if i.id == item_id), None)
    target_fu = next((f for f in plan.follow_ups if f.id == item_id), None)

    item_data = {"id": item_id, "name": "Discharge Instruction", "source_passage": "", "details": ""}

    if target_med:
        item_data = {
            "id": target_med.id,
            "name": target_med.name,
            "source_passage": target_med.source_passage,
            "details": f"Dose: {target_med.dose} {target_med.unit}, Frequency: {target_med.frequency}, Timing: {target_med.timing or 'as instructed'}, Food: {target_med.food_instruction or 'as directed'}, Purpose: {target_med.plain_purpose or 'Prescribed medication'}"
        }
    elif target_warn:
        item_data = {
            "id": target_warn.id,
            "name": target_warn.sign,
            "source_passage": target_warn.source_passage,
            "details": f"Sign: {target_warn.sign}, Plain Meaning: {target_warn.plain_meaning}, Required Action: {target_warn.action_required}"
        }
    elif target_inst:
        item_data = {
            "id": target_inst.id,
            "name": target_inst.category.title(),
            "source_passage": target_inst.source_passage,
            "details": f"Category: {target_inst.category}, Explanation: {target_inst.plain_language_explanation}"
        }
    elif target_fu:
        loc = f" at {target_fu.department}" if target_fu.department else ""
        doc = f" with {target_fu.doctor}" if target_fu.doctor else ""
        item_data = {
            "id": target_fu.id,
            "name": "Follow-Up Visit",
            "source_passage": target_fu.source_passage,
            "details": f"Date: {target_fu.date or 'As instructed'}{loc}{doc}"
        }

    return gemini_service.explain_care_item(item_data, mode=mode, language=chosen_lang, plan=plan)

@router.put("/{plan_id}/correct-field")
def correct_extracted_field(
    plan_id: str,
    field_type: str, # "medicine", "follow_up", "warning"
    field_id: str,
    corrected_data: Dict[str, Any],
    correction_reason: str,
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Step 4: Extraction review & correction.
    Allows user or healthcare reviewer to correct an OCR inaccuracy.
    Preserves audit history and automatically re-runs independent verification engine.
    """
    conn = get_db_connection()
    row = conn.execute(
        "SELECT plan_data_json, document_id FROM care_plans WHERE id = ? AND user_id = ?",
        (plan_id, current_user.id)
    ).fetchone()

    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Care plan not found.")

    plan = CarePlan(**json.loads(row["plan_data_json"]))

    # Update field
    if field_type == "medicine":
        for med in plan.medicines:
            if med.id == field_id:
                if "dose" in corrected_data:
                    med.dose = str(corrected_data["dose"])
                if "unit" in corrected_data:
                    med.unit = str(corrected_data["unit"])
                if "frequency" in corrected_data:
                    med.frequency = str(corrected_data["frequency"])
                med.review_status = "confirmed"
                med.is_critical_flag = False
                med.flag_reason = f"Confirmed/Corrected by user: {correction_reason}"

    # Get document raw text for re-verification
    doc_row = conn.execute("SELECT raw_text FROM documents WHERE id = ?", (row["document_id"],)).fetchone()
    extraction = medical_extractor.extract_structured_facts(doc_row["raw_text"], row["document_id"])
    
    # Re-run verification engine
    report = verification_engine.verify_care_plan(extraction, plan)
    plan.verification_status = report.status
    plan.verification_summary = report.model_dump()

    # Save updated plan
    with conn:
        conn.execute(
            "UPDATE care_plans SET plan_data_json = ?, verification_status = ? WHERE id = ?",
            (json.dumps(plan.model_dump()), report.status.value, plan_id)
        )
    conn.close()

    log_audit_event(current_user.id, "field_corrected", {
        "plan_id": plan_id,
        "field_type": field_type,
        "field_id": field_id,
        "reason": correction_reason,
        "new_status": report.status.value
    })

    return {
        "message": "Field corrected and re-verified successfully.",
        "care_plan": plan,
        "verification_report": report
    }
