"""Shared pytest fixtures. Each test session uses a fresh copy of the database
built from data/processed (the real project database is never modified)."""
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
sys.path.insert(0, str(BACKEND))
sys.path.insert(0, str(ROOT / "sql"))

from import_data import build_database  # noqa: E402


@pytest.fixture(scope="session")
def db_path(tmp_path_factory):
    if not (ROOT / "data" / "processed" / "admissions.csv").exists():
        subprocess.run([sys.executable, str(ROOT / "scripts" / "generate_data.py")], check=True)
        subprocess.run([sys.executable, str(ROOT / "scripts" / "clean_data.py")], check=True)
    path = tmp_path_factory.mktemp("db") / "test_hospitalops.db"
    build_database(path, verbose=False)
    import seed_admin
    seed_admin.seed(str(path), verbose=False)
    return path


@pytest.fixture(scope="session")
def app(db_path):
    from app import create_app
    return create_app({"TESTING": True, "DATABASE_PATH": str(db_path), "SECRET_KEY": "test-secret"})


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, email, password, portal):
    return client.post("/api/auth/login", json={"email": email, "password": password, "portal": portal})


@pytest.fixture
def admin_client(app):
    c = app.test_client()
    r = login(c, "admin@hospitalops.local", "Admin@12345", "admin")
    assert r.status_code == 200, r.get_json()
    c.csrf = r.get_json()["data"]["csrf_token"]
    return c


@pytest.fixture
def analyst_client(app):
    c = app.test_client()
    r = login(c, "analyst@hospitalops.local", "Analyst@12345", "user")
    assert r.status_code == 200, r.get_json()
    c.csrf = r.get_json()["data"]["csrf_token"]
    return c
