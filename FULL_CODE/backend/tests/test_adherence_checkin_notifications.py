import uuid
import json
import pytest
from app.models.database import init_db, get_db_connection

@pytest.fixture(autouse=True)
def setup_database():
    init_db()

def test_daily_checkin_and_reminder_preferences_db():
    u_id = str(uuid.uuid4())
    conn = get_db_connection()
    with conn:
        # Create user
        conn.execute(
            "INSERT INTO users (id, email, password_hash, name, role, preferred_language, accessibility_mode, created_at) "
            "VALUES (?, ?, 'hash123', 'Checkin Patient', 'patient', 'en', 0, '2026-10-31T00:00:00Z')",
            (u_id, f"checkin_{u_id[:6]}@calmcare.in")
        )
        # Create reminder preference
        rem_id = str(uuid.uuid4())
        conn.execute(
            "INSERT INTO reminders (id, user_id, medicine_name, dose, slot, preferred_time, status, created_at) "
            "VALUES (?, ?, 'Metformin 500 mg', '1 tablet', 'Morning', '08:30 AM', 'active', '2026-10-31T00:00:00Z')",
            (rem_id, u_id)
        )
        # Create normal checkin
        chk1_id = str(uuid.uuid4())
        conn.execute(
            "INSERT INTO recovery_checkins (id, user_id, feeling_level, symptoms_json, urgent_flag, completed_meds, notes, created_at) "
            "VALUES (?, ?, 'better', ?, 0, 1, 'Feeling much better after resting.', '2026-10-31T08:00:00Z')",
            (chk1_id, u_id, json.dumps(["Mild fatigue"]))
        )
        # Create urgent checkin
        chk2_id = str(uuid.uuid4())
        conn.execute(
            "INSERT INTO recovery_checkins (id, user_id, feeling_level, symptoms_json, urgent_flag, completed_meds, notes, created_at) "
            "VALUES (?, ?, 'worse', ?, 1, 0, 'Chest feels heavy', '2026-10-31T12:00:00Z')",
            (chk2_id, u_id, json.dumps(["Severe chest pain or heaviness (Urgent)"]))
        )

        # Assertions
        checkins = conn.execute("SELECT * FROM recovery_checkins WHERE user_id = ? ORDER BY created_at DESC", (u_id,)).fetchall()
        assert len(checkins) == 2
        assert checkins[0]["urgent_flag"] == 1
        assert checkins[0]["feeling_level"] == "worse"
        assert checkins[1]["urgent_flag"] == 0

def test_medicine_adherence_and_caregiver_sync_db():
    p_id = str(uuid.uuid4())
    cg_id = str(uuid.uuid4())
    cg_email = f"cg_{cg_id[:6]}@calmcare.in"
    today = "2026-10-31"

    conn = get_db_connection()
    with conn:
        # Create patient & caregiver
        conn.execute(
            "INSERT INTO users (id, email, password_hash, name, role, preferred_language, accessibility_mode, created_at) "
            "VALUES (?, ?, 'hash', 'Patient', 'patient', 'en', 0, '2026-10-31T00:00:00Z')",
            (p_id, f"pat_{p_id[:6]}@calmcare.in")
        )
        conn.execute(
            "INSERT INTO users (id, email, password_hash, name, role, preferred_language, accessibility_mode, created_at) "
            "VALUES (?, ?, 'hash', 'Caregiver', 'caregiver', 'hi', 0, '2026-10-31T00:00:00Z')",
            (cg_id, cg_email)
        )
        # Create share
        conn.execute(
            "INSERT INTO caregiver_shares (id, patient_id, caregiver_email, caregiver_name, permissions, status, created_at) "
            "VALUES (?, ?, ?, 'Caregiver', '[\"view_plan\",\"manage_reminders\"]', 'accepted', '2026-10-31T00:00:00Z')",
            (str(uuid.uuid4()), p_id, cg_email)
        )
        # Patient logs adherence
        conn.execute(
            "INSERT INTO medicine_adherence (id, patient_id, medicine_name, slot, dose, log_date, taken, taken_at, created_at) "
            "VALUES (?, ?, 'Metformin 500 mg', 'Morning', '1 tablet', ?, 1, '2026-10-31T08:35:00Z', '2026-10-31T08:35:00Z')",
            (str(uuid.uuid4()), p_id, today)
        )

        # Check queries
        adh_records = conn.execute("SELECT * FROM medicine_adherence WHERE patient_id = ? AND log_date = ?", (p_id, today)).fetchall()
        assert len(adh_records) == 1
        assert adh_records[0]["medicine_name"] == "Metformin 500 mg"
        assert adh_records[0]["taken"] == 1
