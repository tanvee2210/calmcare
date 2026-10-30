"""
seed.py - CalmCare Database Initialization and Seed Script
Rule 2 compliance: provides reproducible schema creation and synthetic demo data.
"""

import os
import sqlite3
import hashlib
import secrets
from pathlib import Path

DB_FILE = Path(__file__).resolve().parent.parent / "backend" / "app" / "calmcare.db"
SCHEMA_FILE = Path(__file__).resolve().parent / "schema.sql"

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    pw_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    return f"{salt}${pw_hash.hex()}"

def init_and_seed(db_path: Path = DB_FILE):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    with open(SCHEMA_FILE, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    with conn:
        conn.executescript(schema_sql)

        # Seed synthetic demo patient if not exists
        existing_user = conn.execute("SELECT id FROM users WHERE email = 'patient@calmcare.in'").fetchone()
        if not existing_user:
            demo_user_id = "demo-patient-001"
            pw_hash = hash_password("DemoPassword123!")
            conn.execute(
                "INSERT INTO users (id, email, password_hash, name, role, preferred_language, accessibility_mode, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))",
                (demo_user_id, "patient@calmcare.in", pw_hash, "Ramesh Kumar Sharma", "patient", "en", 0)
            )

            # Seed demo caregiver
            cg_user_id = "demo-caregiver-001"
            conn.execute(
                "INSERT INTO users (id, email, password_hash, name, role, preferred_language, accessibility_mode, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))",
                (cg_user_id, "caregiver@calmcare.in", hash_password("DemoPassword123!"), "Sunita Sharma", "caregiver", "hi", 0)
            )

            # Seed caregiver share relationship
            conn.execute(
                "INSERT INTO caregiver_shares (id, patient_id, caregiver_email, caregiver_name, permissions, status, created_at) "
                "VALUES ('demo-share-001', ?, 'caregiver@calmcare.in', 'Sunita Sharma', '[\"view_plan\",\"manage_reminders\"]', 'accepted', datetime('now'))",
                (demo_user_id,)
            )

            print(f"Database initialized and seeded at {db_path}")
            print("  -> Demo Patient: patient@calmcare.in / DemoPassword123!")
            print("  -> Demo Caregiver: caregiver@calmcare.in / DemoPassword123!")
        else:
            print(f"Database schema verified at {db_path}; demo user already exists.")

    conn.close()

if __name__ == "__main__":
    init_and_seed()
