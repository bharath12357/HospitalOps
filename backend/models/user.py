"""User data-access functions. Password hashes never leave this module."""
from werkzeug.security import check_password_hash, generate_password_hash

from database import execute, query_all, query_one

PUBLIC_FIELDS = "user_id, full_name, email, role, created_at, last_login"


def find_by_email(email):
    return query_one("SELECT * FROM users WHERE email = ?", (email.strip().lower(),))


def get_public(user_id):
    return query_one(f"SELECT {PUBLIC_FIELDS} FROM users WHERE user_id = ?", (user_id,))


def list_public():
    return query_all(f"SELECT {PUBLIC_FIELDS} FROM users ORDER BY created_at DESC")


def create_user(full_name, email, password, role="analyst"):
    cur = execute(
        "INSERT INTO users (full_name, email, password_hash, role) VALUES (?, ?, ?, ?)",
        (full_name.strip(), email.strip().lower(), generate_password_hash(password), role),
    )
    return cur.lastrowid


def verify_password(user_row, password):
    return bool(user_row) and check_password_hash(user_row["password_hash"], password)


def touch_last_login(user_id):
    execute("UPDATE users SET last_login = datetime('now') WHERE user_id = ?", (user_id,))
