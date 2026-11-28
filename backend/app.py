"""
HospitalOps Flask application.

Run (Terminal 1):
    cd D:\\HospitalOps\\backend
    ..\\venv\\Scripts\\activate
    python app.py
API base URL: http://127.0.0.1:5000/api
"""
import hmac
import logging
import os
import sys
from pathlib import Path

from flask import Flask, request, session
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import Config  # noqa: E402
from database import close_db, ensure_users_table, scalar  # noqa: E402
from helpers import ApiError, fail, ok  # noqa: E402
from routes import admissions, analytics, appointments, auth, dashboard, departments, patients, reports  # noqa: E402

CSRF_EXEMPT = {"auth.login", "auth.register"}  # no session exists yet; JSON-only bodies required


def create_app(config_overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config_overrides:
        app.config.update(config_overrides)

    if not Path(app.config["DATABASE_PATH"]).exists():
        app.logger.warning("Database not found at %s. Run: python sql\\import_data.py", app.config["DATABASE_PATH"])
    Path(app.config["DATABASE_PATH"]).parent.mkdir(parents=True, exist_ok=True)
    ensure_users_table(app.config["DATABASE_PATH"])
    if not app.config.get("SECRET_KEY_FROM_ENV") and not app.config.get("TESTING"):
        app.logger.warning("SECRET_KEY not set in .env - using a temporary key (sessions reset on restart).")

    CORS(app, origins=app.config["CORS_ORIGINS"], supports_credentials=True,
         allow_headers=["Content-Type", "X-CSRF-Token"], methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"])

    for module in (auth, dashboard, patients, admissions, appointments, departments, analytics, reports):
        app.register_blueprint(module.bp)
    app.teardown_appcontext(close_db)

    @app.before_request
    def csrf_protect():
        if request.method in ("POST", "PUT", "PATCH", "DELETE") and request.endpoint not in CSRF_EXEMPT:
            if not session.get("user_id"):
                return None  # the route itself will answer 401
            sent = request.headers.get("X-CSRF-Token", "")
            expected = session.get("csrf_token", "")
            if not expected or not hmac.compare_digest(sent, expected):
                return fail("Missing or invalid CSRF token. Refresh the page and try again.", 403)
        return None

    @app.after_request
    def security_headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "same-origin"
        if request.path.startswith("/api/"):
            resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.get("/api/health")
    def health():
        try:
            patients_count = scalar("SELECT COUNT(*) FROM patients")
            db_status = "ok"
        except Exception:  # database not imported yet
            patients_count, db_status = None, "database not initialised - run sql/import_data.py"
        return ok({"status": "ok", "database": db_status, "patients": patients_count,
                   "data_notice": "Synthetic data only. Educational / portfolio project."})

    @app.errorhandler(ApiError)
    def handle_api_error(err):
        return fail(err.message, err.status)

    @app.errorhandler(404)
    def not_found(_e):
        return fail("Resource not found.", 404)

    @app.errorhandler(405)
    def method_not_allowed(_e):
        return fail("Method not allowed.", 405)

    @app.errorhandler(Exception)
    def server_error(err):
        if isinstance(err, HTTPException):
            return fail(err.description, err.code)
        app.logger.exception("Unhandled error: %s", err)
        return fail("Internal server error.", 500)

    return app


app = create_app()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    debug = os.getenv("FLASK_DEBUG", "1") == "1"
    print("HospitalOps API running at http://127.0.0.1:5000  (health: http://127.0.0.1:5000/api/health)")
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=debug)
