"""Authentication & authorisation tests."""
import uuid

from tests.conftest import login


def _email():
    return f"user_{uuid.uuid4().hex[:8]}@example.com"


def test_register_success_and_no_password_in_response(client):
    r = client.post("/api/auth/register", json={"full_name": "Test User", "email": _email(), "password": "Passw0rd1"})
    assert r.status_code == 201
    body = r.get_json()
    assert body["data"]["role"] == "analyst"
    assert "password" not in str(body) and "password_hash" not in body["data"]


def test_register_duplicate_email(client):
    email = _email()
    payload = {"full_name": "Dup User", "email": email, "password": "Passw0rd1"}
    assert client.post("/api/auth/register", json=payload).status_code == 201
    payload["email"] = email.upper()  # case-insensitive duplicate
    assert client.post("/api/auth/register", json=payload).status_code == 409


def test_register_cannot_become_admin(client):
    r = client.post("/api/auth/register", json={"full_name": "Sneaky", "email": _email(),
                                                "password": "Passw0rd1", "role": "admin"})
    assert r.status_code == 403


def test_register_validation(client):
    assert client.post("/api/auth/register", json={"full_name": "A", "email": _email(), "password": "Passw0rd1"}).status_code == 400
    assert client.post("/api/auth/register", json={"full_name": "Valid", "email": "bad-email", "password": "Passw0rd1"}).status_code == 400
    assert client.post("/api/auth/register", json={"full_name": "Valid", "email": _email(), "password": "short"}).status_code == 400
    assert client.post("/api/auth/register", data="not json").status_code == 400


def test_user_login_success(client):
    email = _email()
    client.post("/api/auth/register", json={"full_name": "Login User", "email": email, "password": "Passw0rd1"})
    r = login(client, email, "Passw0rd1", "user")
    assert r.status_code == 200
    assert r.get_json()["data"]["csrf_token"]
    me = client.get("/api/auth/me")
    assert me.status_code == 200 and me.get_json()["data"]["user"]["email"] == email


def test_incorrect_password(client):
    assert login(client, "analyst@hospitalops.local", "WrongPass1", "user").status_code == 401


def test_admin_and_user_portals_are_separate(client):
    # admin account cannot use the user login page and vice versa
    assert login(client, "admin@hospitalops.local", "Admin@12345", "user").status_code == 403
    assert login(client, "analyst@hospitalops.local", "Analyst@12345", "admin").status_code == 403
    assert login(client, "admin@hospitalops.local", "Admin@12345", "admin").status_code == 200


def test_session_cookie_is_httponly(client):
    r = login(client, "analyst@hospitalops.local", "Analyst@12345", "user")
    cookie = r.headers.get("Set-Cookie", "")
    assert "HttpOnly" in cookie and "SameSite=Lax" in cookie


def test_logout_requires_csrf_and_clears_session(analyst_client):
    assert analyst_client.post("/api/auth/logout").status_code == 403  # no CSRF header
    r = analyst_client.post("/api/auth/logout", headers={"X-CSRF-Token": analyst_client.csrf})
    assert r.status_code == 200
    assert analyst_client.get("/api/auth/me").status_code == 401


def test_unauthorized_requests(client):
    for url in ["/api/dashboard/summary", "/api/patients", "/api/admissions", "/api/appointments",
                "/api/departments", "/api/analytics/readmissions", "/api/reports"]:
        assert client.get(url).status_code == 401, url


def test_role_based_authorization(analyst_client, admin_client):
    assert analyst_client.get("/api/auth/users").status_code == 403
    assert admin_client.get("/api/auth/users").status_code == 200
    h = {"X-CSRF-Token": analyst_client.csrf}
    assert analyst_client.delete("/api/patients/1", headers=h).status_code == 403
    assert analyst_client.post("/api/admissions", json={}, headers=h).status_code == 403
    assert analyst_client.post("/api/dashboard/simulate", headers=h).status_code == 403
    users = admin_client.get("/api/auth/users").get_json()["data"]
    assert all("password_hash" not in u for u in users)
