import uuid
import pytest
from app.models.database import init_db, get_db_connection

@pytest.fixture(autouse=True)
def setup_database():
    init_db()

def test_conversations_and_caregiver_sharing_db():
    u_id = str(uuid.uuid4())
    cg_id = str(uuid.uuid4())
    patient_email = f"pat_{u_id[:6]}@calmcare.in"
    caregiver_email = f"cg_{u_id[:6]}@calmcare.in"
    
    conn = get_db_connection()
    with conn:
        # Create patient
        conn.execute(
            "INSERT INTO users (id, email, password_hash, name, role, preferred_language, accessibility_mode, created_at) "
            "VALUES (?, ?, 'hash123', 'Conversation User', 'patient', 'en', 0, '2026-10-31T00:00:00Z')",
            (u_id, patient_email)
        )
        # Create caregiver
        conn.execute(
            "INSERT INTO users (id, email, password_hash, name, role, preferred_language, accessibility_mode, created_at) "
            "VALUES (?, ?, 'hash123', 'Partner Caregiver', 'caregiver', 'en', 0, '2026-10-31T00:00:00Z')",
            (cg_id, caregiver_email)
        )
        # Create document
        doc_id = str(uuid.uuid4())
        conn.execute(
            "INSERT INTO documents (id, user_id, filename, file_type, file_size, raw_text, status, created_at) "
            "VALUES (?, ?, 'summary.txt', 'text/plain', 500, 'Acute Bronchitis', 'processed', '2026-10-31T00:00:00Z')",
            (doc_id, u_id)
        )
        # Create conversation
        conv_id = str(uuid.uuid4())
        conn.execute(
            "INSERT INTO conversations (id, user_id, document_id, title, created_at, updated_at) "
            "VALUES (?, ?, ?, 'Bronchitis Care Plan Q&A', '2026-10-31T00:00:00Z', '2026-10-31T00:00:00Z')",
            (conv_id, u_id, doc_id)
        )
        # Add messages
        msg_id1 = str(uuid.uuid4())
        msg_id2 = str(uuid.uuid4())
        conn.execute(
            "INSERT INTO chat_messages (id, conversation_id, sender, text, supporting_quote, caution_message, is_grounded, created_at) "
            "VALUES (?, ?, 'user', 'What is each of my medicines for?', '', '', 1, '2026-10-31T00:00:00Z')",
            (msg_id1, conv_id)
        )
        conn.execute(
            "INSERT INTO chat_messages (id, conversation_id, sender, text, supporting_quote, caution_message, is_grounded, created_at) "
            "VALUES (?, ?, 'assistant', 'Azithromycin is an antibiotic.', 'Azithromycin 500 mg', '', 1, '2026-10-31T00:00:01Z')",
            (msg_id2, conv_id)
        )
        # Share with caregiver
        share_id = str(uuid.uuid4())
        conn.execute(
            "INSERT INTO caregiver_shares (id, patient_id, caregiver_email, caregiver_name, permissions, status, created_at) "
            "VALUES (?, ?, ?, 'Partner Caregiver', '[\"view_plan\",\"manage_reminders\"]', 'accepted', '2026-10-31T00:00:00Z')",
            (share_id, u_id, caregiver_email)
        )
        
        # Verify queries
        convs = conn.execute("SELECT * FROM conversations WHERE user_id = ?", (u_id,)).fetchall()
        assert len(convs) >= 1
        assert convs[0]["title"] == "Bronchitis Care Plan Q&A"
        
        msgs = conn.execute("SELECT * FROM chat_messages WHERE conversation_id = ? ORDER BY created_at ASC", (conv_id,)).fetchall()
        assert len(msgs) == 2
        assert "Azithromycin" in msgs[1]["text"]
        
        shares = conn.execute("SELECT * FROM caregiver_shares WHERE caregiver_email = ?", (caregiver_email,)).fetchall()
        assert len(shares) >= 1
        assert shares[0]["patient_id"] == u_id
