"""Department routes."""
from flask import Blueprint

from database import query_one
from helpers import common_filters, fail, login_required, ok
from services import analytics_service as svc

bp = Blueprint("departments", __name__, url_prefix="/api/departments")


@bp.get("")
@login_required
def list_departments():
    """All departments with live operational metrics (beds, staff, admissions, satisfaction)."""
    return ok(svc.department_metrics(common_filters()))


@bp.get("/<int:department_id>")
@login_required
def get_department(department_id):
    if not query_one("SELECT 1 FROM departments WHERE department_id = ?", (department_id,)):
        return fail("Department not found.", 404)
    f = common_filters()
    f["department_id"] = department_id
    return ok(svc.department_metrics(f)[0])
