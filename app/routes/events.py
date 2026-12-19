import csv
from datetime import datetime, timedelta
from io import StringIO

from flask import Blueprint, jsonify, request, session
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Club, Event, EventApplication, User


events_bp = Blueprint("events", __name__)


def current_user():
    user_id = session.get("user_id")
    user = db.session.get(User, user_id) if user_id else None
    return user if user and user.is_active else None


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


def is_future_event_datetime(value):
    if not value:
        return False
    tomorrow = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    return value >= tomorrow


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


def club_json(club, include_board=False):
    data = {
        "id": club.id,
        "name": club.name,
        "description": club.description,
        "manager_id": club.manager_id,
        "manager_name": club.manager.full_name if club.manager else None,
        "president_name": club.president_name,
        "vice_president_name": club.vice_president_name,
        "logo_url": f"/club-images/{club.logo_path.split('/')[-1]}" if club.logo_path else None,
        "banner_url": f"/club-images/{club.banner_path.split('/')[-1]}" if club.banner_path else None,
    }
    if include_board:
        data["board_members"] = club.board_members or []
    return data


@events_bp.get("/api/clubs")
def list_clubs():
    user = current_user()
    include_board = bool(user and user.role == "coordinator")
    query = Club.query
    search = (request.args.get("q") or "").strip()
    if search:
        query = query.filter(db.func.lower(Club.name).contains(search.casefold()))
    try:
        page = max(int(request.args.get("page", "1")), 1)
        per_page = min(max(int(request.args.get("per_page", "20")), 1), 100)
    except (TypeError, ValueError):
        return jsonify({"errors": ["Sayfalama parametreleri sayı olmalıdır."]}), 400
    total = query.count()
    clubs = query.order_by(Club.name.asc()).offset((page - 1) * per_page).limit(per_page).all()
    return jsonify({
        "clubs": [club_json(club, include_board=include_board) for club in clubs],
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": max((total + per_page - 1) // per_page, 1),
        },
    })


@events_bp.post("/api/clubs/import")
def import_clubs():
    user, error = require_roles("coordinator")
    if error:
        return error

    if request.mimetype == "text/csv":
        try:
            rows = list(csv.DictReader(StringIO(request.get_data(as_text=True))))
        except csv.Error:
            return jsonify({"errors": ["CSV dosyası okunamadı."]}), 400
    elif request.mimetype == "multipart/form-data":
        uploaded = request.files.get("file")
        if not uploaded:
            return jsonify({"errors": ["CSV dosyası file alanında gönderilmelidir."]}), 400
        try:
            rows = list(csv.DictReader(StringIO(uploaded.stream.read().decode("utf-8-sig"))))
        except (UnicodeDecodeError, csv.Error):
            return jsonify({"errors": ["CSV dosyası UTF-8 biçiminde olmalıdır."]}), 400
    else:
        data = request.get_json(silent=True) or {}
        if not isinstance(data, dict):
            return jsonify({"errors": ["JSON gövdesi bir nesne olmalıdır."]}), 400
        rows = data.get("clubs")

    if not isinstance(rows, list) or not rows:
        return jsonify({"errors": ["Kulüp listesi en az bir kulüp içermelidir."]}), 400

    created = 0
    updated = 0
    errors = []
    seen_names = set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append(f"{index + 1}. kayıt geçerli bir nesne değil.")
            continue
        raw_name = row.get("name")
        raw_description = row.get("description")
        if not isinstance(raw_name, str) or (
            raw_description is not None and not isinstance(raw_description, str)
        ):
            errors.append(f"{index + 1}. kulüp adı ve açıklaması metin olmalıdır.")
            continue
        name = raw_name.strip()
        description = raw_description.strip() or None if raw_description is not None else None
        if not name:
            errors.append(f"{index + 1}. kulüp adı zorunludur.")
            continue
        if len(name) > 150:
            errors.append(f"{index + 1}. kulüp adı en fazla 150 karakter olabilir.")
            continue
        name_key = name.casefold()
        if name_key in seen_names:
            continue
        seen_names.add(name_key)
        club = Club.query.filter(db.func.lower(Club.name) == name_key).first()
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


@events_bp.put("/api/clubs/<int:club_id>")
def update_club(club_id):
    user, error = require_roles("club_manager", "coordinator")
    if error:
        return error

    club = db.session.get(Club, club_id)
    if not club:
        return jsonify({"error": "Kulüp bulunamadı."}), 404
    if user.role == "club_manager" and club.manager_id != user.id:
        return jsonify({"error": "Yalnızca kendi kulübünüzü güncelleyebilirsiniz."}), 403

    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"errors": ["JSON gövdesi bir nesne olmalıdır."]}), 400
    if "manager_id" in data:
        return jsonify({"errors": ["Kulüp yöneticisi yalnızca koordinatör tarafından atanabilir."]}), 403

    if "president_name" in data:
        if not isinstance(data["president_name"], str):
            return jsonify({"errors": ["Kulüp başkanı metin olmalıdır."]}), 400
        if user.role != "coordinator":
            return jsonify({"errors": ["Yönetim kurulunu yalnızca koordinatör güncelleyebilir."]}), 403
        club.president_name = data["president_name"].strip() or None
    if "vice_president_name" in data:
        if not isinstance(data["vice_president_name"], str):
            return jsonify({"errors": ["Kulüp başkan yardımcısı metin olmalıdır."]}), 400
        if user.role != "coordinator":
            return jsonify({"errors": ["Yönetim kurulunu yalnızca koordinatör güncelleyebilir."]}), 403
        club.vice_president_name = data["vice_president_name"].strip() or None
    if "board_members" in data:
        if not isinstance(data["board_members"], list):
            return jsonify({"errors": ["Yönetim kurulu bir liste olmalıdır."]}), 400
        if user.role != "coordinator":
            return jsonify({"errors": ["Yönetim kurulunu yalnızca koordinatör güncelleyebilir."]}), 403
        members = []
        for member in data["board_members"]:
            if not isinstance(member, str):
                return jsonify({"errors": ["Yönetim kurulu üyeleri metin olmalıdır."]}), 400
            cleaned = member.strip()
            if cleaned:
                if len(cleaned) > 120:
                    return jsonify({"errors": ["Yönetim kurulu üye adı en fazla 120 karakter olabilir."]}), 400
                members.append(cleaned)
        club.board_members = members

    if "name" in data:
        raw_name = data.get("name")
        if not isinstance(raw_name, str):
            return jsonify({"errors": ["Kulüp adı metin olmalıdır."]}), 400
        name = raw_name.strip()
        if not name:
            return jsonify({"errors": ["Kulüp adı zorunludur."]}), 400
        if len(name) > 150:
            return jsonify({"errors": ["Kulüp adı en fazla 150 karakter olabilir."]}), 400
        duplicate = Club.query.filter(
            db.func.lower(Club.name) == name.casefold(),
            Club.id != club.id,
        ).first()
        if duplicate:
            return jsonify({"errors": ["Bu kulüp adı zaten kayıtlı."]}), 400
        club.name = name
    if "description" in data:
        description = data.get("description")
        if description is not None and not isinstance(description, str):
            return jsonify({"errors": ["Kulüp açıklaması metin olmalıdır."]}), 400
        club.description = description.strip() or None if description is not None else None

    db.session.commit()
    include_board = user.role == "coordinator"
    return jsonify({"message": "Kulüp güncellendi.", "club": club_json(club, include_board=include_board)})


@events_bp.post("/api/clubs/<int:club_id>/manager")
def assign_club_manager(club_id):
    user, error = require_roles("coordinator")
    if error:
        return error

    club = db.session.get(Club, club_id)
    if not club:
        return jsonify({"error": "Kulüp bulunamadı."}), 404

    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"errors": ["JSON gövdesi bir nesne olmalıdır."]}), 400
    try:
        raw_user_id = data["user_id"]
        if isinstance(raw_user_id, bool) or not isinstance(raw_user_id, (int, str)):
            raise ValueError
        user_id = int(raw_user_id)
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
    return jsonify({"message": "Kulüp yöneticisi atandı.", "club": club_json(club, include_board=True)})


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
    return jsonify({"message": "Kulüp yöneticiliği kaldırıldı.", "club": club_json(club, include_board=True)})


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

    status = (request.args.get("status") or "").strip()
    search = (request.args.get("q") or "").strip().casefold()
    if status in ("pending", "approved", "rejected"):
        query = query.filter_by(status=status)
    if search:
        query = query.filter(
            db.or_(
                db.func.lower(Event.title).contains(search),
                db.func.lower(Event.location).contains(search),
            )
        )
    try:
        page = max(int(request.args.get("page", "1")), 1)
        per_page = min(max(int(request.args.get("per_page", "20")), 1), 100)
    except (TypeError, ValueError):
        return jsonify({"errors": ["Sayfalama parametreleri sayı olmalıdır."]}), 400
    total = query.count()
    events = query.order_by(Event.starts_at.asc()).offset((page - 1) * per_page).limit(per_page).all()
    return jsonify({
        "events": [event_json(event) for event in events],
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": max((total + per_page - 1) // per_page, 1),
        },
    })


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
    if not isinstance(data, dict):
        return jsonify({"errors": ["JSON gövdesi bir nesne olmalıdır."]}), 400
    raw_title = data.get("title")
    raw_description = data.get("description")
    raw_location = data.get("location")
    title = raw_title.strip() if isinstance(raw_title, str) else ""
    description = raw_description.strip() if isinstance(raw_description, str) else ""
    location = raw_location.strip() if isinstance(raw_location, str) else ""
    starts_at = parse_datetime(data.get("starts_at"))

    try:
        raw_capacity = data.get("capacity")
        capacity = int(raw_capacity) if raw_capacity not in (None, "") else None
        if isinstance(raw_capacity, bool) or isinstance(raw_capacity, float):
            raise ValueError
    except (TypeError, ValueError):
        capacity = -1

    errors = []
    if not title:
        errors.append("Etkinlik adı zorunludur.")
    if not description:
        errors.append("Açıklama zorunludur.")
    if not location:
        errors.append("Konum zorunludur.")
    if len(title) > 180:
        errors.append("Etkinlik adı en fazla 180 karakter olabilir.")
    if len(description) > 5000:
        errors.append("Açıklama en fazla 5000 karakter olabilir.")
    if len(location) > 180:
        errors.append("Konum en fazla 180 karakter olabilir.")
    if not starts_at:
        errors.append("Geçerli bir başlangıç tarihi giriniz.")
    elif not is_future_event_datetime(starts_at):
        errors.append("Etkinlik tarihi bugünden sonraki bir gün olmalıdır.")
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
    if not isinstance(data, dict):
        return jsonify({"errors": ["JSON gövdesi bir nesne olmalıdır."]}), 400
    if "title" in data:
        if not isinstance(data["title"], str):
            return jsonify({"errors": ["Etkinlik adı metin olmalıdır."]}), 400
        event.title = data["title"].strip()
        if len(event.title) > 180:
            return jsonify({"errors": ["Etkinlik adı en fazla 180 karakter olabilir."]}), 400
    if "description" in data:
        if not isinstance(data["description"], str):
            return jsonify({"errors": ["Açıklama metin olmalıdır."]}), 400
        event.description = data["description"].strip()
        if len(event.description) > 5000:
            return jsonify({"errors": ["Açıklama en fazla 5000 karakter olabilir."]}), 400
    if "location" in data:
        if not isinstance(data["location"], str):
            return jsonify({"errors": ["Konum metin olmalıdır."]}), 400
        event.location = data["location"].strip()
        if len(event.location) > 180:
            return jsonify({"errors": ["Konum en fazla 180 karakter olabilir."]}), 400
    if "starts_at" in data:
        starts_at = parse_datetime(data.get("starts_at"))
        if not starts_at:
            return jsonify({"errors": ["Geçerli bir başlangıç tarihi giriniz."]}), 400
        if not is_future_event_datetime(starts_at):
            return jsonify({"errors": ["Etkinlik tarihi bugünden sonraki bir gün olmalıdır."]}), 400
        event.starts_at = starts_at
    if "capacity" in data:
        try:
            if isinstance(data["capacity"], bool) or isinstance(data["capacity"], float):
                raise ValueError
            event.capacity = int(data["capacity"])
        except (TypeError, ValueError):
            return jsonify({"errors": ["Kontenjan geçerli bir sayı olmalıdır."]}), 400

    if not event.title or not event.description or not event.location:
        return jsonify({"errors": ["Etkinlik adı, açıklama ve konum boş olamaz."]}), 400
    if event.capacity is not None and event.capacity < 1:
        return jsonify({"errors": ["Kontenjan en az 1 olmalıdır."]}), 400
    approved_count = sum(application.status == "approved" for application in event.applications)
    if event.capacity is not None and event.capacity < approved_count:
        return jsonify({"errors": ["Kontenjan kabul edilmiş başvuru sayısından az olamaz."]}), 400

    if user.role == "club_manager" and event.status == "approved":
        event.status = "pending"
        event.rejection_reason = None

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
    if not isinstance(data, dict):
        return jsonify({"errors": ["JSON gövdesi bir nesne olmalıdır."]}), 400
    status = data.get("status")
    if status not in ("approved", "rejected"):
        return jsonify({"errors": ["Durum approved veya rejected olmalıdır."]}), 400
    raw_reason = data.get("rejection_reason", "")
    if raw_reason is not None and not isinstance(raw_reason, str):
        return jsonify({"errors": ["Red açıklaması metin olmalıdır."]}), 400
    rejection_reason = (raw_reason or "").strip()
    if status == "rejected" and not rejection_reason:
        return jsonify({"errors": ["Red açıklaması zorunludur."]}), 400
    if len(rejection_reason) > 1000:
        return jsonify({"errors": ["Red açıklaması en fazla 1000 karakter olabilir."]}), 400

    event.status = status
    event.rejection_reason = rejection_reason if status == "rejected" else None
    db.session.commit()
    return jsonify({"message": "Etkinlik incelendi.", "event": event_json(event)})


@events_bp.post("/api/events/<int:event_id>/apply")
def apply_event(event_id):
    user, error = require_roles("student")
    if error:
        return error

    event = db.session.get(Event, event_id, with_for_update=True)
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
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Bu etkinliğe zaten başvurmuşsunuz."}), 400
    return jsonify({"message": "Başvurunuz alındı.", "application": application_json(application)}), 201


@events_bp.get("/api/my-applications")
def my_applications():
    user, error = require_roles("student")
    if error:
        return error
    query = EventApplication.query.filter_by(student_id=user.id)
    status = (request.args.get("status") or "").strip()
    if status in ("submitted", "approved", "rejected"):
        query = query.filter_by(status=status)
    try:
        page = max(int(request.args.get("page", "1")), 1)
        per_page = min(max(int(request.args.get("per_page", "20")), 1), 100)
    except (TypeError, ValueError):
        return jsonify({"errors": ["Sayfalama parametreleri sayı olmalıdır."]}), 400
    total = query.count()
    applications = query.order_by(EventApplication.created_at.desc()).offset((page - 1) * per_page).limit(per_page).all()
    return jsonify({
        "applications": [application_json(application) for application in applications],
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": max((total + per_page - 1) // per_page, 1),
        },
    })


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
    application = db.session.get(EventApplication, application_id, with_for_update=True)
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
    if not isinstance(data, dict):
        return jsonify({"errors": ["JSON gövdesi bir nesne olmalıdır."]}), 400
    status = data.get("status")
    if status not in ("approved", "rejected"):
        return jsonify({"errors": ["Durum approved veya rejected olmalıdır."]}), 400

    if status == "approved" and application.status != "approved":
        event = db.session.get(Event, application.event_id, with_for_update=True)
        approved_count = EventApplication.query.filter_by(event_id=application.event_id, status="approved").count()
        if event.capacity is not None and approved_count >= event.capacity:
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
