import uuid
import json
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, status

from app.api.auth import get_current_user
from app.models.schemas import (
    UserResponse, CaregiverInvite, CaregiverResponse, CaregiverConsentUpdate,
    CaregiverAdherenceSummary, CaregiverAdherenceItem
)
from app.models.database import get_db_connection, log_audit_event

router = APIRouter(prefix="/api/caregivers", tags=["Caregiver Access & Consent"])

@router.post("/invite", response_model=CaregiverResponse)
def invite_caregiver(req: CaregiverInvite, current_user: UserResponse = Depends(get_current_user)):
    """
    Feature 11: Patient and caregiver mode.
    Patient grants explicit, revocable consent to a trusted family member.
    """
    conn = get_db_connection()
    c_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()
    caregiver_email = req.caregiver_email.strip().lower()

    with conn:
        conn.execute(
            """INSERT INTO caregiver_shares (id, patient_id, caregiver_email, caregiver_name, permissions, status, created_at)
               VALUES (?, ?, ?, ?, ?, 'active', ?)""",
            (c_id, current_user.id, caregiver_email, req.caregiver_name.strip(), json.dumps(req.permissions), now)
        )
    conn.close()

    log_audit_event(current_user.id, "caregiver_invited", {
        "caregiver_email": caregiver_email,
        "permissions": req.permissions
    })

    return CaregiverResponse(
        id=c_id,
        patient_id=current_user.id,
        caregiver_email=caregiver_email,
        caregiver_name=req.caregiver_name.strip(),
        permissions=req.permissions,
        status="active",
        created_at=now
    )

@router.get("/list", response_model=List[CaregiverResponse])
def list_caregivers(current_user: UserResponse = Depends(get_current_user)):
    conn = get_db_connection()
    rows = conn.execute(
        "SELECT * FROM caregiver_shares WHERE patient_id = ? ORDER BY created_at DESC",
        (current_user.id,)
    ).fetchall()
    conn.close()

    res = []
    for r in rows:
        res.append(CaregiverResponse(
            id=r["id"],
            patient_id=r["patient_id"],
            caregiver_email=r["caregiver_email"],
            caregiver_name=r["caregiver_name"],
            permissions=json.loads(r["permissions"]),
            status=r["status"],
            created_at=r["created_at"]
        ))
    return res

@router.put("/{share_id}/status", response_model=CaregiverResponse)
def update_caregiver_status(
    share_id: str,
    update: CaregiverConsentUpdate,
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Allows patient to revoke consent at any time.
    """
    conn = get_db_connection()
    row = conn.execute(
        "SELECT * FROM caregiver_shares WHERE id = ? AND patient_id = ?",
        (share_id, current_user.id)
    ).fetchone()

    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Caregiver share record not found.")

    with conn:
        conn.execute(
            "UPDATE caregiver_shares SET status = ? WHERE id = ?",
            (update.status, share_id)
        )
    conn.close()

    log_audit_event(current_user.id, "caregiver_status_updated", {
        "share_id": share_id,
        "new_status": update.status
    })

    return CaregiverResponse(
        id=row["id"],
        patient_id=current_user.id,
        caregiver_email=row["caregiver_email"],
        caregiver_name=row["caregiver_name"],
        permissions=json.loads(row["permissions"]),
        status=update.status,
        created_at=row["created_at"]
    )

@router.post("/accept-invite/{share_id}")
def accept_invite(share_id: str, current_user: UserResponse = Depends(get_current_user)):
    """Accept a caregiver invitation if current user email matches caregiver_email."""
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM caregiver_shares WHERE id = ?", (share_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Invitation not found.")
    
    if row["caregiver_email"].lower() != current_user.email.lower():
        conn.close()
        raise HTTPException(status_code=403, detail="Email mismatch. You cannot accept this invitation.")
    
    with conn:
        conn.execute("UPDATE caregiver_shares SET status = 'active' WHERE id = ?", (share_id,))
    conn.close()
    return {"status": "success", "message": "Caregiver invitation accepted"}

@router.get("/shared-with-me")
def list_shared_patients(current_user: UserResponse = Depends(get_current_user)):
    """List all patients who have granted active consent to the current user as caregiver."""
    conn = get_db_connection()
    rows = conn.execute(
        """SELECT cs.id as share_id, cs.patient_id, cs.permissions, cs.status, cs.created_at,
                  u.name as patient_name, u.email as patient_email
           FROM caregiver_shares cs
           JOIN users u ON cs.patient_id = u.id
           WHERE LOWER(cs.caregiver_email) = LOWER(?) AND cs.status = 'active'
           ORDER BY cs.created_at DESC""",
        (current_user.email,)
    ).fetchall()
    conn.close()

    result = []
    for r in rows:
        result.append({
            "share_id": r["share_id"],
            "patient_id": r["patient_id"],
            "patient_name": r["patient_name"],
            "patient_email": r["patient_email"],
            "permissions": json.loads(r["permissions"]),
            "status": r["status"],
            "created_at": r["created_at"]
        })
    return result

@router.get("/patient-plan/{patient_id}")
def get_patient_plan_for_caregiver(patient_id: str, current_user: UserResponse = Depends(get_current_user)):
    """Verify active caregiver consent before returning patient's care plan."""
    conn = get_db_connection()
    share = conn.execute(
        """SELECT permissions, status FROM caregiver_shares 
           WHERE patient_id = ? AND LOWER(caregiver_email) = LOWER(?) AND status = 'active'""",
        (patient_id, current_user.email)
    ).fetchone()

    if not share:
        conn.close()
        raise HTTPException(status_code=403, detail="Access denied. No active caregiver consent from this patient.")

    perms = json.loads(share["permissions"])
    if "view_plan" not in perms and "read_only" not in perms and "manage_reminders" not in perms:
        conn.close()
        raise HTTPException(status_code=403, detail="Access denied. Permission does not allow viewing care plan.")

    patient_row = conn.execute("SELECT id, name, email FROM users WHERE id = ?", (patient_id,)).fetchone()
    if not patient_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Patient account not found.")

    plan_row = conn.execute(
        "SELECT plan_data_json FROM care_plans WHERE user_id = ? ORDER BY version DESC LIMIT 1",
        (patient_id,)
    ).fetchone()

    reminders = conn.execute(
        "SELECT * FROM reminders WHERE user_id = ? AND status = 'active'",
        (patient_id,)
    ).fetchall()
    conn.close()

    if not plan_row:
        raise HTTPException(
            status_code=404,
            detail=f"{patient_row['name']} has not uploaded a discharge summary yet. Once they upload their summary, their recovery guide will appear here."
        )

    plan_data = json.loads(plan_row["plan_data_json"])
    reminder_list = [dict(r) for r in reminders]
    return {
        "care_plan": plan_data,
        "patient_name": patient_row["name"],
        "patient_email": patient_row["email"],
        "patient_id": patient_id,
        "reminders": reminder_list,
        "permissions": perms
    }

@router.get("/adherence/{patient_id}", response_model=CaregiverAdherenceSummary)
def get_patient_adherence_for_caregiver(
    patient_id: str,
    date: Optional[str] = None,
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Caregiver monitoring: Synchronizes medicine adherence with caregiver dashboard.
    Verifies active caregiver authorization.
    Cross-references patient's prescribed timetable/medicines with adherence confirmations.
    """
    if not date:
        date = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    conn = get_db_connection()
    share = conn.execute(
        """SELECT permissions, status FROM caregiver_shares 
           WHERE patient_id = ? AND LOWER(caregiver_email) = LOWER(?) AND status = 'active'""",
        (patient_id, current_user.email)
    ).fetchone()

    if not share:
        conn.close()
        raise HTTPException(status_code=403, detail="Access denied. You do not have active consent from this patient.")

    patient_row = conn.execute("SELECT id, name, email FROM users WHERE id = ?", (patient_id,)).fetchone()
    if not patient_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Patient account not found.")

    plan_row = conn.execute(
        "SELECT plan_data_json FROM care_plans WHERE user_id = ? ORDER BY version DESC LIMIT 1",
        (patient_id,)
    ).fetchone()

    adh_rows = conn.execute(
        "SELECT medicine_name, slot, dose, taken, taken_at FROM medicine_adherence WHERE patient_id = ? AND log_date = ?",
        (patient_id, date)
    ).fetchall()
    conn.close()

    adh_map = {}
    for r in adh_rows:
        key = f"{r['medicine_name'].strip().lower()}_{r['slot'].strip().lower()}"
        adh_map[key] = {
            "taken": bool(r["taken"]),
            "taken_at": r["taken_at"]
        }

    records: List[CaregiverAdherenceItem] = []
    
    if plan_row:
        plan_data = json.loads(plan_row["plan_data_json"])
        meds = plan_data.get("medications", [])
        
        for m in meds:
            med_name = m.get("name", "Unknown Medicine")
            dose = m.get("prescribed_dose") or f"{m.get('dose', '')} {m.get('unit', '')}".strip() or "As documented"
            timing = (m.get("timing") or m.get("frequency") or "").lower()
            
            slots_for_med = []
            if any(w in timing for w in ["morning", "breakfast", "am", "od", "once daily", "bd", "twice daily", "tds", "thrice daily", "qid"]):
                slots_for_med.append("Morning")
            if any(w in timing for w in ["afternoon", "lunch", "midday", "tds", "thrice daily", "qid"]):
                slots_for_med.append("Afternoon")
            if any(w in timing for w in ["evening", "dinner", "pm", "bd", "twice daily", "tds", "thrice daily", "qid"]):
                slots_for_med.append("Evening")
            if any(w in timing for w in ["bedtime", "night", "hs", "sleep"]):
                slots_for_med.append("Bedtime")
            if not slots_for_med:
                slots_for_med.append("Daily Routine")

            for s in slots_for_med:
                key = f"{med_name.strip().lower()}_{s.strip().lower()}"
                adh_entry = adh_map.get(key)
                if adh_entry and adh_entry["taken"]:
                    status_str = "Taken"
                    taken_at = adh_entry["taken_at"]
                else:
                    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
                    if date < today_str:
                        status_str = "Missed"
                    else:
                        status_str = "Pending"
                    taken_at = None

                records.append(CaregiverAdherenceItem(
                    medicine_name=med_name,
                    slot=s,
                    dose=dose,
                    status=status_str,
                    taken_at=taken_at,
                    log_date=date
                ))

    for r in adh_rows:
        matched = any(rec.medicine_name.strip().lower() == r["medicine_name"].strip().lower() and rec.slot.strip().lower() == r["slot"].strip().lower() for rec in records)
        if not matched:
            records.append(CaregiverAdherenceItem(
                medicine_name=r["medicine_name"],
                slot=r["slot"],
                dose=r["dose"] or "As documented",
                status="Taken" if r["taken"] else "Pending",
                taken_at=r["taken_at"],
                log_date=date
            ))

    total = len(records)
    taken_cnt = sum(1 for rec in records if rec.status == "Taken")
    pct = int(round((taken_cnt / total * 100))) if total > 0 else 0

    return CaregiverAdherenceSummary(
        patient_id=patient_id,
        patient_name=patient_row["name"],
        date=date,
        total_medicines=total,
        taken_count=taken_cnt,
        adherence_percentage=pct,
        records=records
    )

