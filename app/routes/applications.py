from flask import Blueprint, render_template, request

from app.mock_data.applications import (
    APPLICATION_FILTERS,
    APPLICATION_STATUS,
    DEMO_APPLICATIONS,
)
from app.mock_data.events import EVENTS

applications_bp = Blueprint("applications", __name__)


@applications_bp.get("/student/applications")
def student_applications():
    events_by_id = {event["id"]: event for event in EVENTS}
    applications = []
    for application in DEMO_APPLICATIONS:
        event = events_by_id.get(application["event_id"])
        status = APPLICATION_STATUS.get(application["status"])
        if event is None or status is None:
            continue
        applications.append({**application, "event": event, "status_info": status})

    counts = {item["key"]: 0 for item in APPLICATION_FILTERS}
    counts["all"] = len(applications)
    for application in applications:
        counts[application["status_info"]["filter"]] += 1

    selected_filter = request.args.get("status", "all").strip()
    allowed_filters = {item["key"] for item in APPLICATION_FILTERS}
    if selected_filter not in allowed_filters:
        selected_filter = "all"
    visible_applications = [
        application for application in applications
        if selected_filter == "all"
        or application["status_info"]["filter"] == selected_filter
    ]

    return render_template(
        "student/applications.html",
        navigation="student",
        applications=visible_applications,
        filters=APPLICATION_FILTERS,
        counts=counts,
        selected_filter=selected_filter,
        total_count=len(applications),
    )
