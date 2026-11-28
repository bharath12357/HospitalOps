"""Shared helpers: JSON responses, validation, pagination, auth decorators."""
import re
from datetime import date, datetime
from functools import wraps

from flask import current_app, jsonify, request, session

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


class ApiError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def ok(data=None, status=200, **extra):
    body = {"success": True, "data": data}
    body.update(extra)
    return jsonify(body), status


def fail(message, status=400):
    return jsonify({"success": False, "error": message}), status


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError("Request body must be a JSON object (Content-Type: application/json).")
    return data


def parse_date(value, field, required=False):
    if value in (None, ""):
        if required:
            raise ApiError(f"{field} is required (YYYY-MM-DD).")
        return None
    try:
        return datetime.strptime(str(value), "%Y-%m-%d").date().isoformat()
    except ValueError:
        raise ApiError(f"{field} must be a valid date in YYYY-MM-DD format.")


def parse_int(value, field, minimum=None, maximum=None, required=False):
    if value in (None, ""):
        if required:
            raise ApiError(f"{field} is required.")
        return None
    try:
        num = int(value)
    except (TypeError, ValueError):
        raise ApiError(f"{field} must be a whole number.")
    if minimum is not None and num < minimum:
        raise ApiError(f"{field} must be at least {minimum}.")
    if maximum is not None and num > maximum:
        raise ApiError(f"{field} must be at most {maximum}.")
    return num


def parse_choice(value, field, choices, required=False):
    if value in (None, ""):
        if required:
            raise ApiError(f"{field} is required.")
        return None
    if value not in choices:
        raise ApiError(f"{field} must be one of: {', '.join(choices)}.")
    return value


def pagination():
    page = parse_int(request.args.get("page"), "page", minimum=1) or 1
    size = parse_int(request.args.get("page_size"), "page_size", minimum=1,
                     maximum=current_app.config["MAX_PAGE_SIZE"]) or 20
    return page, size, (page - 1) * size


def paged(items, total, page, size):
    return {"items": items, "total": total, "page": page, "page_size": size,
            "total_pages": max(1, -(-total // size))}


def common_filters():
    """start_date / end_date / department_id query filters used by dashboards."""
    start = parse_date(request.args.get("start_date"), "start_date")
    end = parse_date(request.args.get("end_date"), "end_date")
    if start and end and start > end:
        raise ApiError("start_date cannot be after end_date.")
    dept = parse_int(request.args.get("department_id"), "department_id", minimum=1)
    return {"start_date": start, "end_date": end, "department_id": dept}


def today_iso():
    return date.today().isoformat()


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return fail("Authentication required. Please log in.", 401)
        return fn(*args, **kwargs)
    return wrapper


def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            if not session.get("user_id"):
                return fail("Authentication required. Please log in.", 401)
            if session.get("role") not in roles:
                return fail("You do not have permission to perform this action.", 403)
            return fn(*args, **kwargs)
        return wrapper
    return decorator
