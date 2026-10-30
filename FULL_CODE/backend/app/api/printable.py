import os
import json
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse, Response
from app.api.auth import get_current_user
from app.models.schemas import UserResponse, CarePlan
from app.models.database import get_db_connection
from app.services.pdf_report_service import pdf_report_service
from app.services.translation_service import translation_service

router = APIRouter(prefix="/api/printable", tags=["Printable Outputs & Export"])

@router.get("/fridge-sheet/{plan_id}")
def download_fridge_sheet(
    plan_id: str,
    lang: Optional[str] = None,
    current_user: UserResponse = Depends(get_current_user)
):
    """
    Feature 12: One-page fridge sheet PDF download.
    Generates high-contrast, clean printable PDF containing only verified essentials.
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
            raise HTTPException(status_code=403, detail="Access denied. Unauthorized to export this plan.")
    conn.close()

    plan = CarePlan(**json.loads(row["plan_data_json"]))
    chosen_lang = lang or row["language"] or current_user.preferred_language or "en"

    # If the requested language differs from base or is non-English, generate fresh verified translation
    if chosen_lang != "en":
        conn = get_db_connection()
        base_en_row = conn.execute(
            "SELECT plan_data_json FROM care_plans WHERE document_id = ? AND language = 'en' ORDER BY version DESC LIMIT 1",
            (plan.document_id,)
        ).fetchone()
        conn.close()
        source_plan = CarePlan(**json.loads(base_en_row["plan_data_json"])) if base_en_row else plan
        try:
            plan = translation_service.translate_care_plan(source_plan, chosen_lang)
        except Exception as e:
            print("Fridge sheet fresh translation warning:", e)
    elif plan.language != "en":
        conn = get_db_connection()
        base_en_row = conn.execute(
            "SELECT plan_data_json FROM care_plans WHERE document_id = ? AND language = 'en' ORDER BY version DESC LIMIT 1",
            (plan.document_id,)
        ).fetchone()
        conn.close()
        if base_en_row:
            plan = CarePlan(**json.loads(base_en_row["plan_data_json"]))

    pdf_path = pdf_report_service.generate_fridge_sheet(plan, language=chosen_lang)

    return FileResponse(
        path=pdf_path,
        filename=f"CalmCare_Fridge_Sheet_{plan_id[:8]}.pdf",
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="CalmCare_Fridge_Sheet_{plan_id[:8]}.pdf"'}
    )

@router.get("/calendar-export/{plan_id}")
def export_calendar_ics(plan_id: str, current_user: UserResponse = Depends(get_current_user)):
    """
    Feature 17: Calendar export for documented follow-up appointments.
    Generates a standard .ics iCalendar file.
    """
    conn = get_db_connection()
    row = conn.execute(
        "SELECT plan_data_json, user_id FROM care_plans WHERE id = ?",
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
            raise HTTPException(status_code=403, detail="Access denied. Unauthorized to export calendar for this plan.")
    conn.close()

    plan = CarePlan(**json.loads(row["plan_data_json"]))
    
    if not plan.follow_ups or not plan.follow_ups[0].date:
        raise HTTPException(status_code=400, detail="No specific appointment date documented in this summary.")

    fu = plan.follow_ups[0]
    # Build standard RFC 5545 iCalendar content
    ics_lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//CalmCare Healthcare Companion//EN",
        "BEGIN:VEVENT",
        f"SUMMARY:Hospital Follow-up: {fu.department or 'OPD'}",
        f"DESCRIPTION:Follow-up review with {fu.doctor or 'Doctor'}. Source note: {fu.source_passage}",
        f"LOCATION:{fu.location or 'Hospital OPD'}",
        f"STATUS:CONFIRMED",
        "END:VEVENT",
        "END:VCALENDAR"
    ]
    ics_content = "\r\n".join(ics_lines)

    return Response(
        content=ics_content,
        media_type="text/calendar",
        headers={"Content-Disposition": f"attachment; filename=calmcare_appointment_{plan_id[:8]}.ics"}
    )
