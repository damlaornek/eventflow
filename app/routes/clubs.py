from pathlib import Path
from uuid import uuid4

from flask import Blueprint, current_app, jsonify, render_template, request, send_from_directory, session

from app.extensions import db
from app.models import Club, Event, User
from app.mock_data.clubs import CATEGORIES, CLUBS

clubs_bp = Blueprint("clubs", __name__)


def club_image_json(club):
    return {
        "logo_url": f"/club-images/{Path(club.logo_path).name}" if club.logo_path else None,
        "banner_url": f"/club-images/{Path(club.banner_path).name}" if club.banner_path else None,
    }


@clubs_bp.post("/api/clubs/<int:club_id>/images")
def upload_club_images(club_id):
    user_id = session.get("user_id")
    user = db.session.get(User, user_id) if user_id else None
    if not user or not user.is_active:
        return jsonify({"error": "Giriş yapmanız gerekiyor."}), 401
    if user.role not in ("club_manager", "coordinator"):
        return jsonify({"error": "Bu işlem için yetkiniz yok."}), 403

    club = db.session.get(Club, club_id)
    if club is None:
        return jsonify({"error": "Kulüp bulunamadı."}), 404
    if user.role == "club_manager" and club.manager_id != user.id:
        return jsonify({"error": "Yalnızca kendi kulübünüzün görsellerini değiştirebilirsiniz."}), 403

    allowed = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
    upload_dir = Path(current_app.instance_path) / "club-images"
    upload_dir.mkdir(parents=True, exist_ok=True)
    updated = {}

    for field, limit_bytes in (("logo", 1 * 1024 * 1024), ("banner", 3 * 1024 * 1024)):
        uploaded = request.files.get(field)
        if not uploaded or not uploaded.filename:
            continue
        mime = (uploaded.mimetype or "").lower()
        if mime not in allowed:
            return jsonify({"error": f"{field} için yalnızca JPG, PNG veya WebP dosyası yükleyebilirsiniz."}), 400
        payload = uploaded.stream.read(limit_bytes + 1)
        if len(payload) > limit_bytes:
            return jsonify({"error": f"{field} görseli boyut limiti aşıldı."}), 400
        if mime == "image/jpeg" and not payload.startswith(b"\xff\xd8\xff"):
            return jsonify({"error": "Geçersiz JPG dosyası."}), 400
        if mime == "image/png" and not payload.startswith(b"\x89PNG\r\n\x1a\n"):
            return jsonify({"error": "Geçersiz PNG dosyası."}), 400
        if mime == "image/webp" and not (payload.startswith(b"RIFF") and payload[8:12] == b"WEBP"):
            return jsonify({"error": "Geçersiz WebP dosyası."}), 400

        old_relative = club.logo_path if field == "logo" else club.banner_path
        if old_relative:
            old_path = Path(current_app.instance_path) / old_relative
            if old_path.is_file():
                old_path.unlink()
        filename = f"{uuid4().hex}{allowed[mime]}"
        (upload_dir / filename).write_bytes(payload)
        relative_path = f"club-images/{filename}"
        if field == "logo":
            club.logo_path = relative_path
        else:
            club.banner_path = relative_path
        updated[f"{field}_url"] = f"/club-images/{filename}"

    if not updated:
        return jsonify({"error": "En az bir kulüp görseli seçilmelidir."}), 400

    db.session.commit()
    return jsonify({"message": "Kulüp görselleri güncellendi.", **updated})


@clubs_bp.get("/club-images/<path:filename>")
def club_image_file(filename):
    return send_from_directory(Path(current_app.instance_path) / "club-images", filename)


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
            "president_name": db_club.president_name or mock_club.get("president_name"),
            "vice_president_name": db_club.vice_president_name,
            "advisor_name": mock_club.get("advisor_name"),
            "official_url": mock_club.get("official_url"),
            **club_image_json(db_club),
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
        "president_name": db_club.president_name or mock_club.get("president_name"),
        "vice_president_name": db_club.vice_president_name,
        "advisor_name": mock_club.get("advisor_name"),
        "official_url": mock_club.get("official_url"),
        **club_image_json(db_club),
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
