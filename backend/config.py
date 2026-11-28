"""Application configuration - values come from environment variables (.env)."""
import os
import secrets
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BASE_DIR / ".env")


def _bool(name, default):
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    SECRET_KEY_FROM_ENV = bool(os.getenv("SECRET_KEY"))
    DATABASE_PATH = os.getenv("DATABASE_PATH") or str(PROJECT_ROOT / "data" / "hospitalops.db")

    # Session cookie security
    SESSION_COOKIE_NAME = "hospitalops_session"
    SESSION_COOKIE_HTTPONLY = True                          # JavaScript cannot read the cookie
    SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
    SESSION_COOKIE_SECURE = _bool("SESSION_COOKIE_SECURE", False)  # True in production (HTTPS)
    PERMANENT_SESSION_LIFETIME = timedelta(hours=int(os.getenv("SESSION_HOURS", "8")))

    CORS_ORIGINS = [o.strip() for o in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]

    # Configurable operational alert thresholds
    ALERT_OCCUPANCY_PCT = float(os.getenv("ALERT_OCCUPANCY_PCT", "85"))
    ALERT_CANCELLATION_PCT = float(os.getenv("ALERT_CANCELLATION_PCT", "20"))
    ALERT_WAIT_MINUTES = float(os.getenv("ALERT_WAIT_MINUTES", "60"))
    ALERT_SATISFACTION_MIN = float(os.getenv("ALERT_SATISFACTION_MIN", "3.5"))

    MAX_PAGE_SIZE = 100
    TESTING = False
