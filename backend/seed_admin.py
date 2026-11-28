"""
Create (or reset) the demo ADMIN account and a demo ANALYST (user) account.

Run:  cd D:\\HospitalOps\\backend
      python seed_admin.py

Credentials come from .env (ADMIN_EMAIL, ADMIN_PASSWORD, ANALYST_EMAIL,
ANALYST_PASSWORD) or fall back to local demo defaults. Change them before
showing the project publicly.
"""
import os
import sqlite3
import sys
from pathlib import Path

from werkzeug.security import generate_password_hash

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import Config  # noqa: E402
from database import ensure_users_table  # noqa: E402

ACCOUNTS = [
    ("Demo Administrator", os.getenv("ADMIN_EMAIL", "admin@hospitalops.local"),
     os.getenv("ADMIN_PASSWORD", "Admin@12345"), "admin"),
    ("Demo Analyst", os.getenv("ANALYST_EMAIL", "analyst@hospitalops.local"),
     os.getenv("ANALYST_PASSWORD", "Analyst@12345"), "analyst"),
]


def seed(db_path=Config.DATABASE_PATH, verbose=True):
    ensure_users_table(db_path)
    conn = sqlite3.connect(db_path)
    for name, email, password, role in ACCOUNTS:
        email = email.strip().lower()
        hashed = generate_password_hash(password)
        if conn.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
            conn.execute("UPDATE users SET password_hash = ?, role = ?, full_name = ? WHERE email = ?",
                         (hashed, role, name, email))
            action = "updated"
        else:
            conn.execute("INSERT INTO users (full_name, email, password_hash, role) VALUES (?, ?, ?, ?)",
                         (name, email, hashed, role))
            action = "created"
        if verbose:
            print(f"  {role:<8} {action}: {email} / {password}")
    conn.commit()
    conn.close()


if __name__ == "__main__":
    print(f"Seeding demo accounts into {Config.DATABASE_PATH}")
    seed()
    print("Done. Admin -> Admin Login page, Analyst -> User Login page.")
