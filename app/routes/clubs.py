from flask import Blueprint, render_template, request

from app.mock_data.clubs import CATEGORIES, CLUBS
from app.mock_data.events import EVENTS

clubs_bp = Blueprint("clubs", __name__)


@clubs_bp.get("/clubs")
def list_clubs():
    query = request.args.get("q", "").strip()
    area = request.args.get("area", "").strip()
    normalized_query = query.casefold()
    visible_clubs = [
        club for club in CLUBS
        if (not area or area in club["activity_areas"])
        and (
            not normalized_query
            or normalized_query in club["name"].casefold()
            or any(normalized_query in item.casefold() for item in club["activity_areas"])
            or normalized_query in club["description"].casefold()
        )
    ]
    return render_template(
        "clubs/list.html",
        navigation="student",
        clubs=visible_clubs,
        categories=CATEGORIES,
        query=query,
        selected_area=area,
    )


@clubs_bp.get("/clubs/<int:club_id>")
def club_detail(club_id):
    club = next((item for item in CLUBS if item["id"] == club_id), None)
    if club is None:
        return render_template("clubs/not_found.html", navigation="student"), 404

    club_events = [
        event for event in EVENTS
        if event.get("club_id") == club_id
        or event.get("club", "").casefold() == club["name"].casefold()
    ]
    return render_template(
        "clubs/profile.html",
        navigation="student",
        club=club,
        events=club_events,
    )
