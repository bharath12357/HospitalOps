"""Analytics routes - all values calculated from the database."""
from flask import Blueprint

from helpers import common_filters, login_required, ok
from services import analytics_service as svc

bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")


@bp.get("/department-performance")
@login_required
def department_performance():
    rows = svc.department_metrics(common_filters())
    return ok(sorted(rows, key=lambda d: d["efficiency_rank"]))


@bp.get("/length-of-stay")
@login_required
def length_of_stay():
    return ok(svc.length_of_stay(common_filters()))


@bp.get("/patient-satisfaction")
@login_required
def patient_satisfaction():
    return ok(svc.patient_satisfaction(common_filters()))


@bp.get("/readmissions")
@login_required
def readmissions():
    return ok(svc.readmissions(common_filters()))


@bp.get("/waiting-time")
@login_required
def waiting_time():
    return ok(svc.waiting_time(common_filters()))


@bp.get("/patient-flow")
@login_required
def patient_flow():
    return ok(svc.admissions_trend(common_filters()))
