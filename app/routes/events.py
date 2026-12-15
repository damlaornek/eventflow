from datetime import datetime

from flask import Blueprint, jsonify, request, session

from app.extensions import db
from app.models import Club, Event, EventApplication, User


events_bp = Blueprint("events", __name__)


def current_user():
    user_id = session.get("user_id")
    return db.session.get(User, user_id) if user_id else None


def require_roles(*roles):
    user = current_user()
    if not user or not user.is_active:
        return None, (jsonify({"error": "Giriş yapmanız gerekiyor."}), 401)
    if user.role not in roles:
        return None, (jsonify({"error": "Bu işlem için yetkiniz yok."}), 403)
    return user, None


def parse_datetime(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is not None:
            parsed = parsed.replace(tzinfo=None)
        return parsed
    except (AttributeError, ValueError):
        return None


def event_json(event):
    accepted_count = sum(application.status == "approved" for application in event.applications)
    return {
        "id": event.id,
        "title": event.title,
        "description": event.description,
        "location": event.location,
        "starts_at": event.starts_at.isoformat(),
        "capacity": event.capacity,
        "status": event.status,
        "rejection_reason": event.rejection_reason,
        "club_id": event.club_id,
        "club_name": event.club.name if event.club else None,
        "accepted_count": accepted_count,
        "created_at": event.created_at.isoformat(),
    }


def application_json(application):
    return {
        "id": application.id,
        "event_id": application.event_id,
        "event_title": application.event.title if application.event else None,
        "student_id": application.student_id,
        "student_name": application.student.full_name if application.student else None,
        "status": application.status,
        "created_at": application.created_at.isoformat(),
    }


def club_json(club):
    return {
        "id": club.id,
        "name": club.name,
        "description": club.description,
        "manager_id": club.manager_id,
        "manager_name": club.manager.full_name if club.manager else None,
    }


@events_bp.get("/api/clubs")
def list_clubs():
    clubs = Club.query.order_by(Club.name.asc()).all()
    return jsonify({"clubs": [club_json(club) for club in clubs]})


@events_bp.post("/api/clubs/import")
def import_clubs():
    user, error = require_roles("coordinator")
    if error:
        return error

    data = request.get_json(silent=True) or {}
    rows = data.get("clubs")
    if not isinstance(rows, list) or not rows:
        return jsonify({"errors": ["clubs alanı en az bir kulüp içeren liste olmalıdır."]}), 400

    created = 0
    updated = 0
    errors = []
    seen_names = set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append(f"{index + 1}. kayıt geçerli bir nesne değil.")
            continue
        name = (row.get("name") or "").strip()
        description = (row.get("description") or "").strip() or None
        if not name:
            errors.append(f"{index + 1}. kulüp adı zorunludur.")
            continue
        name_key = name.casefold()
        if name_key in seen_names:
            continue
        seen_names.add(name_key)
        club = Club.query.filter_by(name=name).first()
        if club:
            club.description = description
            updated += 1
        else:
            db.session.add(Club(name=name, description=description))
            created += 1

    if errors:
        db.session.rollback()
        return jsonify({"errors": errors}), 400

    db.session.commit()
    return jsonify({"message": "Kulüp listesi içe aktarıldı.", "created": created, "updated": updated}), 200


@events_bp.post("/api/clubs/<int:club_id>/manager")
def assign_club_manager(club_id):
    user, error = require_roles("coordinator")
    if error:
        return error

    club = db.session.get(Club, club_id)
    if not club:
        return jsonify({"error": "Kulüp bulunamadı."}), 404

    data = request.get_json(silent=True) or {}
    try:
        user_id = int(data["user_id"])
    except (KeyError, TypeError, ValueError):
        return jsonify({"errors": ["Geçerli bir kullanıcı kimliği giriniz."]}), 400

    target = db.session.get(User, user_id)
    if not target or not target.is_active or target.role not in ("student", "club_manager"):
        return jsonify({"error": "Atanacak kullanıcı bulunamadı veya uygun rolü taşımıyor."}), 400

    existing = Club.query.filter_by(manager_id=target.id).first()
    if existing and existing.id != club.id:
        return jsonify({"error": "Bu kullanıcı başka bir kulübün yöneticisi."}), 400

    if club.manager_id and club.manager_id != target.id:
        previous = db.session.get(User, club.manager_id)
        if previous and not Club.query.filter(Club.manager_id == previous.id, Club.id != club.id).first():
            previous.role = "student"

    club.manager_id = target.id
    target.role = "club_manager"
    db.session.commit()
    return jsonify({"message": "Kulüp yöneticisi atandı.", "club": club_json(club)})


@events_bp.delete("/api/clubs/<int:club_id>/manager")
def revoke_club_manager(club_id):
    user, error = require_roles("coordinator")
    if error:
        return error

    club = db.session.get(Club, club_id)
    if not club:
        return jsonify({"error": "Kulüp bulunamadı."}), 404
    if not club.manager_id:
        return jsonify({"error": "Kulübün atanmış yöneticisi yok."}), 400

    previous = db.session.get(User, club.manager_id)
    club.manager_id = None
    if previous and not Club.query.filter(Club.manager_id == previous.id).first():
        previous.role = "student"

    db.session.commit()
    return jsonify({"message": "Kulüp yöneticiliği kaldırıldı.", "club": club_json(club)})


@events_bp.get("/api/events")
def list_events():
    user = current_user()
    query = Event.query

    if not user:
        query = query.filter_by(status="approved")
    elif user.role == "student":
        query = query.filter_by(status="approved")
    elif user.role == "club_manager":
        club = Club.query.filter_by(manager_id=user.id).first()
        query = query.filter_by(club_id=club.id) if club else query.filter(Event.id == -1)

    events = query.order_by(Event.starts_at.asc()).all()
    return jsonify({"events": [event_json(event) for event in events]})


@events_bp.get("/api/events/<int:event_id>")
def get_event(event_id):
    event = db.session.get(Event, event_id)
    if not event:
        return jsonify({"error": "Etkinlik bulunamadı."}), 404

    user = current_user()
    if event.status != "approved" and (not user or user.role not in ("coordinator", "club_manager")):
        return jsonify({"error": "Bu etkinliği görüntüleme yetkiniz yok."}), 403

    if user and user.role == "club_manager":
        club = Club.query.filter_by(manager_id=user.id).first()
        if not club or event.club_id != club.id:
            return jsonify({"error": "Bu etkinliği görüntüleme yetkiniz yok."}), 403

    return jsonify({"event": event_json(event)})


@events_bp.post("/api/events")
def create_event():
    user, error = require_roles("club_manager", "coordinator")
    if error:
        return error

    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()
    location = (data.get("location") or "").strip()
    starts_at = parse_datetime(data.get("starts_at"))

    try:
        capacity = int(data["capacity"]) if data.get("capacity") not in (None, "") else None
    except (TypeError, ValueError):
        capacity = -1

    errors = []
    if not title:
        errors.append("Etkinlik adı zorunludur.")
    if not description:
        errors.append("Açıklama zorunludur.")
    if not location:
        errors.append("Konum zorunludur.")
    if not starts_at:
        errors.append("Geçerli bir başlangıç tarihi giriniz.")
    if capacity is not None and capacity < 1:
        errors.append("Kontenjan en az 1 olmalıdır.")

    club = None
    if user.role == "club_manager":
        club = Club.query.filter_by(manager_id=user.id).first()
        if not club:
            errors.append("Bu kullanıcıya bağlı kulüp bulunamadı.")
    else:
        club_id = data.get("club_id")
        if club_id:
            try:
                club = db.session.get(Club, int(club_id))
                if not club:
                    errors.append("Kulüp bulunamadı.")
            except (TypeError, ValueError):
                club = None
                errors.append("Kulüp kimliği geçerli bir sayı olmalıdır.")
        elif club_id is not None:
            club = None
            errors.append("Kulüp kimliği boş olamaz.")
        if not club and not errors:
            club = Club.query.first()
        if not club:
            errors.append("Etkinlik için kullanılabilecek kulüp bulunamadı.")

    if errors:
        return jsonify({"errors": errors}), 400

    event = Event(
        title=title,
        description=description,
        location=location,
        starts_at=starts_at,
        capacity=capacity,
        status="pending",
        club_id=club.id,
    )
    db.session.add(event)
    db.session.commit()
    return jsonify({"message": "Etkinlik oluşturuldu.", "event": event_json(event)}), 201


@events_bp.put("/api/events/<int:event_id>")
def update_event(event_id):
    event = db.session.get(Event, event_id)
    if not event:
        return jsonify({"error": "Etkinlik bulunamadı."}), 404

    user, error = require_roles("club_manager", "coordinator")
    if error:
        return error

    if user.role == "club_manager":
        club = Club.query.filter_by(manager_id=user.id).first()
        if not club or event.club_id != club.id:
            return jsonify({"error": "Bu etkinliği güncelleme yetkiniz yok."}), 403

    data = request.get_json(silent=True) or {}
    if "title" in data:
        event.title = (data["title"] or "").strip()
    if "description" in data:
        event.description = (data["description"] or "").strip()
    if "location" in data:
        event.location = (data["location"] or "").strip()
    if "starts_at" in data:
        starts_at = parse_datetime(data.get("starts_at"))
        if not starts_at:
            return jsonify({"errors": ["Geçerli bir başlangıç tarihi giriniz."]}), 400
        event.starts_at = starts_at
    if "capacity" in data:
        try:
            event.capacity = int(data["capacity"])
        except (TypeError, ValueError):
            return jsonify({"errors": ["Kontenjan geçerli bir sayı olmalıdır."]}), 400

    if not event.title or not event.description or not event.location:
        return jsonify({"errors": ["Etkinlik adı, açıklama ve konum boş olamaz."]}), 400
    if event.capacity is not None and event.capacity < 1:
        return jsonify({"errors": ["Kontenjan en az 1 olmalıdır."]}), 400

    db.session.commit()
    return jsonify({"message": "Etkinlik güncellendi.", "event": event_json(event)})


@events_bp.delete("/api/events/<int:event_id>")
def delete_event(event_id):
    event = db.session.get(Event, event_id)
    if not event:
        return jsonify({"error": "Etkinlik bulunamadı."}), 404

    user, error = require_roles("club_manager", "coordinator")
    if error:
        return error

    if user.role == "club_manager":
        club = Club.query.filter_by(manager_id=user.id).first()
        if not club or event.club_id != club.id:
            return jsonify({"error": "Bu etkinliği silme yetkiniz yok."}), 403

    db.session.delete(event)
    db.session.commit()
    return jsonify({"message": "Etkinlik silindi."})


@events_bp.post("/api/events/<int:event_id>/review")
def review_event(event_id):
    user, error = require_roles("coordinator")
    if error:
        return error

    event = db.session.get(Event, event_id)
    if not event:
        return jsonify({"error": "Etkinlik bulunamadı."}), 404

    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if status not in ("approved", "rejected"):
        return jsonify({"errors": ["Durum approved veya rejected olmalıdır."]}), 400

    event.status = status
    event.rejection_reason = (data.get("rejection_reason") or "").strip() if status == "rejected" else None
    db.session.commit()
    return jsonify({"message": "Etkinlik incelendi.", "event": event_json(event)})


@events_bp.post("/api/events/<int:event_id>/apply")
def apply_event(event_id):
    user, error = require_roles("student")
    if error:
        return error

    event = db.session.get(Event, event_id)
    if not event:
        return jsonify({"error": "Etkinlik bulunamadı."}), 404
    if event.status != "approved":
        return jsonify({"error": "Yalnızca onaylı etkinliklere başvurabilirsiniz."}), 400

    if EventApplication.query.filter_by(event_id=event.id, student_id=user.id).first():
        return jsonify({"error": "Bu etkinliğe zaten başvurmuşsunuz."}), 400

    approved_count = EventApplication.query.filter_by(event_id=event.id, status="approved").count()
    if event.capacity is not None and approved_count >= event.capacity:
        return jsonify({"error": "Etkinlik kontenjanı dolmuştur."}), 400

    application = EventApplication(event_id=event.id, student_id=user.id, status="submitted")
    db.session.add(application)
    db.session.commit()
    return jsonify({"message": "Başvurunuz alındı.", "application": application_json(application)}), 201


@events_bp.get("/api/my-applications")
def my_applications():
    user, error = require_roles("student")
    if error:
        return error

    applications = EventApplication.query.filter_by(student_id=user.id).order_by(EventApplication.created_at.desc()).all()
    return jsonify({"applications": [application_json(application) for application in applications]})


@events_bp.get("/api/events/<int:event_id>/applications")
def event_applications(event_id):
    event = db.session.get(Event, event_id)
    if not event:
        return jsonify({"error": "Etkinlik bulunamadı."}), 404

    user, error = require_roles("club_manager", "coordinator")
    if error:
        return error

    if user.role == "club_manager":
        club = Club.query.filter_by(manager_id=user.id).first()
        if not club or event.club_id != club.id:
            return jsonify({"error": "Bu etkinliğin başvurularını görüntüleme yetkiniz yok."}), 403

    applications = EventApplication.query.filter_by(event_id=event.id).order_by(EventApplication.created_at.desc()).all()
    return jsonify({"applications": [application_json(application) for application in applications]})


@events_bp.post("/api/applications/<int:application_id>/status")
def application_status(application_id):
    application = db.session.get(EventApplication, application_id)
    if not application:
        return jsonify({"error": "Başvuru bulunamadı."}), 404

    user, error = require_roles("club_manager", "coordinator")
    if error:
        return error

    if user.role == "club_manager":
        club = Club.query.filter_by(manager_id=user.id).first()
        if not club or application.event.club_id != club.id:
            return jsonify({"error": "Bu başvuruyu güncelleme yetkiniz yok."}), 403

    data = request.get_json(silent=True) or {}
    status = data.get("status")
    if status not in ("approved", "rejected"):
        return jsonify({"errors": ["Durum approved veya rejected olmalıdır."]}), 400

    if status == "approved" and application.status != "approved":
        approved_count = EventApplication.query.filter_by(event_id=application.event_id, status="approved").count()
        if application.event.capacity is not None and approved_count >= application.event.capacity:
            return jsonify({"error": "Etkinlik kontenjanı dolmuştur."}), 400

    application.status = status
    db.session.commit()
    return jsonify({"message": "Başvuru durumu güncellendi.", "application": application_json(application)})


@events_bp.get("/api/dashboard/summary")
def dashboard_summary():
    user, error = require_roles("student", "club_manager", "coordinator")
    if error:
        return error

    if user.role == "student":
        applications = EventApplication.query.filter_by(student_id=user.id).all()
        return jsonify({
            "role": user.role,
            "total_applications": len(applications),
            "approved_applications": sum(application.status == "approved" for application in applications),
            "pending_applications": sum(application.status == "submitted" for application in applications),
        })

    if user.role == "club_manager":
        club = Club.query.filter_by(manager_id=user.id).first()
        events = Event.query.filter_by(club_id=club.id).all() if club else []
        event_ids = [event.id for event in events]
        applications = EventApplication.query.filter(EventApplication.event_id.in_(event_ids)).all() if event_ids else []
        return jsonify({
            "role": user.role,
            "total_events": len(events),
            "pending_events": sum(event.status == "pending" for event in events),
            "approved_events": sum(event.status == "approved" for event in events),
            "total_applications": len(applications),
        })

    events = Event.query.all()
    applications = EventApplication.query.all()
    return jsonify({
        "role": user.role,
        "total_events": len(events),
        "pending_events": sum(event.status == "pending" for event in events),
        "approved_events": sum(event.status == "approved" for event in events),
        "total_applications": len(applications),
    })
