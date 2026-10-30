import uuid
import pytest
from app.models.database import init_db, get_db_connection
from app.api.auth import hash_password, verify_password, create_access_token

@pytest.fixture(autouse=True)
def setup_database():
    init_db()

def test_user_password_hashing():
    pw = "Password123!Secure"
    hashed = hash_password(pw)
    assert hashed != pw
    assert verify_password(pw, hashed) is True
    assert verify_password("WrongPw!", hashed) is False

def test_access_token_creation_and_expiration():
    uid = str(uuid.uuid4())
    token, exp = create_access_token(uid, "test@test.com", "patient")
    assert token is not None
    assert len(token) > 20
    assert exp is not None

def test_user_db_persistence():
    uid = str(uuid.uuid4())
    email = f"patient_{uid[:8]}@test.com"
    hashed = hash_password("Password123!")
    conn = get_db_connection()
    with conn:
        conn.execute(
            "INSERT INTO users (id, email, password_hash, name, role, preferred_language, accessibility_mode, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (uid, email, hashed, "Ananya Sen", "patient", "hi", 0, "2026-10-31T00:00:00Z")
        )
        row = conn.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
        assert row is not None
        assert row["email"] == email
        assert row["role"] == "patient"
