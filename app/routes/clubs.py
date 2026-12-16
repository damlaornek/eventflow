from flask import Blueprint, render_template, request

from app.extensions import db
from app.models import Club, Event
from app.mock_data.clubs import CATEGORIES, CLUBS

clubs_bp = Blueprint("clubs", __name__)


@clubs_bp.get("/clubs")
def list_clubs():
    query = request.args.get("q", "").strip()
    area = request.args.get("area", "").strip()
    normalized_query = query.casefold()
    db_clubs = Club.query.order_by(Club.name.asc()).all()
    mock_by_name = {club["name"].casefold(): club for club in CLUBS}
    visible_clubs = []

    for db_club in db_clubs:
        mock_club = mock_by_name.get(db_club.name.casefold(), {})
        club = {
            "id": db_club.id,
            "name": db_club.name,
            "description": db_club.description or mock_club.get("description") or "",
            "activity_areas": mock_club.get("activity_areas", []),
            "foundation_year": mock_club.get("foundation_year"),
            "purpose": mock_club.get("purpose"),
            "president_name": mock_club.get("president_name"),
            "advisor_name": mock_club.get("advisor_name"),
            "official_url": mock_club.get("official_url", "#"),
        }
        if (
            (not area or area in club["activity_areas"])
            and (
                not normalized_query
                or normalized_query in club["name"].casefold()
                or any(normalized_query in item.casefold() for item in club["activity_areas"])
                or normalized_query in club["description"].casefold()
            )
        ):
            visible_clubs.append(club)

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
    db_club = db.session.get(Club, club_id)
    if db_club is None:
        return render_template("clubs/not_found.html", navigation="student"), 404

    mock_club = next(
        (club for club in CLUBS if club["name"].casefold() == db_club.name.casefold()),
        {},
    )
    club = {
        "id": db_club.id,
        "name": db_club.name,
        "description": db_club.description or mock_club.get("description") or "",
        "activity_areas": mock_club.get("activity_areas", []),
        "foundation_year": mock_club.get("foundation_year"),
        "purpose": mock_club.get("purpose"),
        "president_name": mock_club.get("president_name"),
        "advisor_name": mock_club.get("advisor_name"),
        "official_url": mock_club.get("official_url", "#"),
    }
    club_events = []
    for event in db_club.events:
        if event.status != "approved":
            continue
        club_events.append({
            "id": event.id,
            "title": event.title,
            "category": "Etkinlik",
            "date": event.starts_at.strftime("%d %B %Y"),
            "time": event.starts_at.strftime("%H.%M"),
            "location": event.location,
            "image": "images/events/community.svg",
        })

    return render_template(
        "clubs/profile.html",
        navigation="student",
        club=club,
        events=club_events,
    )
