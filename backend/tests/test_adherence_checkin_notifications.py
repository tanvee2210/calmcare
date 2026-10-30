import urllib.request
import json
import pytest

BASE_URL = "http://127.0.0.1:8000"

def post_json(endpoint: str, data: dict, token: str = None) -> tuple[int, dict]:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        f"{BASE_URL}{endpoint}",
        data=json.dumps(data).encode("utf-8"),
        headers=headers,
        method="POST"
    )
    try:
        with urllib.request.urlopen(req) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return resp.status, body
    except urllib.error.HTTPError as e:
        body = json.loads(e.read().decode("utf-8"))
        return e.code, body

def get_json(endpoint: str, token: str = None) -> tuple[int, dict]:
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        f"{BASE_URL}{endpoint}",
        headers=headers,
        method="GET"
    )
    try:
        with urllib.request.urlopen(req) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            return resp.status, body
    except urllib.error.HTTPError as e:
        body = json.loads(e.read().decode("utf-8"))
        return e.code, body

def test_daily_checkin_and_reminder_preferences():
    # 1. Register a test patient
    import uuid
    uid = uuid.uuid4().hex[:8]
    email = f"patient_{uid}@example.com"
    status, reg_body = post_json("/api/auth/register", {
        "name": f"Test Patient {uid}",
        "email": email,
        "password": "Password123!",
        "role": "patient",
        "preferred_language": "en"
    })
    assert status == 200, f"Register failed: {reg_body}"
    token = reg_body["access_token"]
    user_id = reg_body["user"]["id"]

    # 2. Save reminder preference
    status, rem_res = post_json("/api/reminders/create", {
        "medicine_name": "Metformin 500 mg",
        "dose": "1 tablet",
        "reminder_slot": "Morning",
        "user_preferred_time": "08:30 AM"
    }, token=token)
    assert status == 200, f"Save reminder preference failed: {rem_res}"
    assert "id" in rem_res
    assert rem_res["message"] == "Reminder preference saved successfully."

    # 3. Submit daily check-in (both normal and with notes)
    status, checkin_res = post_json("/api/reminders/check-in", {
        "feeling_level": "better",
        "symptoms": ["Mild fatigue"],
        "completed_all_meds": True,
        "notes": "Feeling much better after resting."
    }, token=token)
    assert status == 200, f"Submit daily check-in failed: {checkin_res}"
    assert checkin_res["id"]
    assert checkin_res["urgent_symptom_detected"] is False

    # 4. Submit urgent check-in to verify urgent triage alert
    status, urgent_res = post_json("/api/reminders/check-in", {
        "feeling_level": "worse",
        "symptoms": ["Severe chest pain or heaviness (Urgent)"],
        "completed_all_meds": False,
        "notes": "Chest feels heavy"
    }, token=token)
    assert status == 200
    assert urgent_res["urgent_symptom_detected"] is True
    assert "URGENT ATTENTION REQUIRED" in urgent_res["urgent_guidance"]

    # 5. Fetch check-in history
    status, hist_res = get_json("/api/reminders/check-in/history", token=token)
    assert status == 200
    assert len(hist_res["checkins"]) >= 2
    assert hist_res["checkins"][0]["feeling_level"] == "worse"
    assert hist_res["checkins"][1]["feeling_level"] == "better"

def test_medicine_adherence_and_caregiver_sync():
    import uuid
    uid = uuid.uuid4().hex[:8]
    patient_email = f"pat_{uid}@example.com"
    caregiver_email = f"cg_{uid}@example.com"

    # Register patient
    _, p_body = post_json("/api/auth/register", {
        "name": f"Patient {uid}",
        "email": patient_email,
        "password": "Password123!",
        "role": "patient",
        "preferred_language": "en"
    })
    p_token = p_body["access_token"]
    p_id = p_body["user"]["id"]

    # Register caregiver
    _, c_body = post_json("/api/auth/register", {
        "name": f"Caregiver {uid}",
        "email": caregiver_email,
        "password": "Password123!",
        "role": "caregiver",
        "preferred_language": "hi"
    })
    c_token = c_body["access_token"]

    # Patient invites caregiver
    status, inv_body = post_json("/api/caregivers/invite", {
        "caregiver_email": caregiver_email,
        "caregiver_name": f"Caregiver {uid}",
        "permissions": ["view_plan", "manage_reminders"]
    }, token=p_token)
    assert status == 200

    # Patient ticks medicine-taken checkbox
    today = "2026-10-30"
    status, adh_res = post_json("/api/reminders/adherence", {
        "medicine_name": "Metformin 500 mg",
        "slot": "Morning",
        "dose": "1 tablet",
        "log_date": today,
        "taken": True
    }, token=p_token)
    assert status == 200
    assert adh_res["taken"] is True
    assert adh_res["taken_at"] is not None

    # Patient retrieves own adherence for today
    status, pat_adh = get_json(f"/api/reminders/adherence?date={today}", token=p_token)
    assert status == 200
    assert len(pat_adh["records"]) == 1
    assert pat_adh["records"][0]["medicine_name"] == "Metformin 500 mg"
    assert pat_adh["records"][0]["taken"] is True

    # Caregiver monitors patient adherence
    status, cg_adh = get_json(f"/api/caregivers/adherence/{p_id}?date={today}", token=c_token)
    assert status == 200
    assert cg_adh["patient_id"] == p_id
    assert cg_adh["taken_count"] >= 1
    assert any(r["medicine_name"] == "Metformin 500 mg" and r["status"] == "Taken" for r in cg_adh["records"])

    # Unauthorized third-party user cannot view patient adherence
    _, unauth_body = post_json("/api/auth/register", {
        "name": f"Stranger {uid}",
        "email": f"stranger_{uid}@test.com",
        "password": "Password123!",
        "role": "caregiver"
    })
    status, unauth_adh = get_json(f"/api/caregivers/adherence/{p_id}?date={today}", token=unauth_body["access_token"])
    assert status == 403, "Unauthorized caregiver must be denied 403 Forbidden"
