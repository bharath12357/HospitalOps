"""Authentication routes: register, separate admin / user login, logout, me."""
import secrets
import sqlite3

from flask import Blueprint, session

from helpers import EMAIL_RE, ApiError, fail, json_body, login_required, ok, role_required
from models import user as users

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _start_session(user_row):
    session.clear()                       # prevents session fixation
    session.permanent = True
    session["user_id"] = user_row["user_id"]
    session["role"] = user_row["role"]
    session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def _validate_password(password):
    if len(password) < 8 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        raise ApiError("Password must be at least 8 characters and contain letters and numbers.")


@bp.post("/register")
def register():
    data = json_body()
    full_name = str(data.get("full_name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    role = str(data.get("role", "analyst")).strip().lower()
    if role != "analyst":
        return fail("Self-registration is only allowed for the Analyst (user) role. "
                    "Administrator accounts are created by the system owner.", 403)
    if not (2 <= len(full_name) <= 100):
        raise ApiError("Full name must be between 2 and 100 characters.")
    if not EMAIL_RE.match(email) or len(email) > 120:
        raise ApiError("Please enter a valid email address.")
    _validate_password(password)
    if "confirm_password" in data and data["confirm_password"] != password:
        raise ApiError("Passwords do not match.")
    if users.find_by_email(email):
        return fail("An account with this email already exists.", 409)
    try:
        user_id = users.create_user(full_name, email, password, "analyst")
    except sqlite3.IntegrityError:
        return fail("An account with this email already exists.", 409)
    return ok(users.get_public(user_id), 201, message="Registration successful. You can now log in.")


@bp.post("/login")
def login():
    """portal = 'admin' (Admin Login page) or 'user' (User Login page)."""
    data = json_body()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    portal = str(data.get("portal", "user")).strip().lower()
    if portal not in ("admin", "user"):
        raise ApiError("portal must be 'admin' or 'user'.")
    if not email or not password:
        raise ApiError("Email and password are required.")
    row = users.find_by_email(email)
    if not users.verify_password(row, password):
        return fail("Invalid email or password.", 401)
    if portal == "admin" and row["role"] != "admin":
        return fail("This account is not an administrator. Please use the User Login page.", 403)
    if portal == "user" and row["role"] == "admin":
        return fail("Administrator accounts must sign in from the Admin Login page.", 403)
    csrf = _start_session(row)
    users.touch_last_login(row["user_id"])
    return ok({"user": users.get_public(row["user_id"]), "csrf_token": csrf}, message="Login successful.")


@bp.post("/logout")
@login_required
def logout():
    session.clear()
    return ok(None, message="Logged out successfully.")


@bp.get("/me")
@login_required
def me():
    user = users.get_public(session["user_id"])
    if not user:
        session.clear()
        return fail("Session expired. Please log in again.", 401)
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return ok({"user": user, "csrf_token": session["csrf_token"]})


@bp.get("/users")
@role_required("admin")
def list_users():
    return ok(users.list_public())
