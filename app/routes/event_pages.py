"""HTML shells for the student event discovery flow."""

from flask import Blueprint, render_template

event_pages_bp = Blueprint("event_pages", __name__)


@event_pages_bp.get("/events")
def list_events():
    return render_template(
        "events/list.html",
        navigation="student",
    )


@event_pages_bp.get("/events/<int:event_id>")
def event_detail(event_id):
    return render_template(
        "events/detail.html",
        navigation="student",
        event_id=event_id,
    )
