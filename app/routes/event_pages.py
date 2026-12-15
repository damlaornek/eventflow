"""HTML discovery pages backed by frontend mock data.

The API blueprint in ``app.routes.events`` remains responsible for /api/events.
"""

from flask import Blueprint, render_template, request

from app.mock_data.events import CATEGORIES, EVENTS

event_pages_bp = Blueprint("event_pages", __name__)


@event_pages_bp.get("/events")
def list_events():
    query = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    normalized_query = query.casefold()

    visible_events = [
        event for event in EVENTS
        if (not category or category == event["category"])
        and (
            not normalized_query
            or normalized_query in event["title"].casefold()
            or normalized_query in event["club"].casefold()
        )
    ]
    return render_template(
        "events/list.html",
        navigation="student",
        events=visible_events,
        categories=CATEGORIES,
        query=query,
        selected_category=category,
    )


@event_pages_bp.get("/events/<int:event_id>")
def event_detail(event_id):
    event = next((item for item in EVENTS if item["id"] == event_id), None)
    if event is None:
        return render_template("events/not_found.html", navigation="student"), 404

    event_by_id = {item["id"]: item for item in EVENTS}
    related_events = [
        event_by_id[related_id]
        for related_id in event["details"]["related_ids"]
        if related_id in event_by_id
    ]
    return render_template(
        "events/detail.html",
        navigation="student",
        event=event,
        related_events=related_events,
    )
