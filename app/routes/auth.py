from functools import wraps
from datetime import datetime, timedelta, timezone
import re

from flask import current_app
from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models import LoginAttempt, User

auth_bp = Blueprint("auth", __name__)

EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def is_university_email(email):
    domain = email.rpartition("@")[2].casefold()
    allowed_domain = current_app.config["UNIVERSITY_EMAIL_DOMAIN"].strip().casefold()
    return domain == allowed_domain or domain.endswith(f".{allowed_domain}")


def utc_now():
    return datetime.now(timezone.utc)


def as_aware(value):
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def login_required(view_func):
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            if request.is_json or request.path.startswith("/api/"):
                return jsonify({"error": "Giriş yapmanız gerekiyor."}), 401
            flash("Bu sayfayı görmek için giriş yapmalısınız.", "error")
            return redirect(url_for("main.login"))
        return view_func(*args, **kwargs)

    return wrapped


def roles_required(*allowed_roles):
    def decorator(view_func):
        @wraps(view_func)
        def wrapped(*args, **kwargs):
            user_id = session.get("user_id")
            if not user_id:
                if request.is_json or request.path.startswith("/api/"):
                    return jsonify({"error": "Giriş yapmanız gerekiyor."}), 401
                return redirect(url_for("main.login"))

            user = db.session.get(User, user_id)
            if not user or not user.is_active or user.role not in allowed_roles:
                if request.is_json or request.path.startswith("/api/"):
                    return jsonify({"error": "Bu işlem için yetkiniz yok."}), 403
                flash("Bu işlem için yetkiniz yok.", "error")
                return redirect(url_for("main.index"))
            return view_func(*args, **kwargs)

        return wrapped

    return decorator


@auth_bp.post("/register")
def register():
    data = (request.get_json(silent=True) or {}) if request.is_json else request.form
    if not isinstance(data, dict):
        return jsonify({"errors": ["JSON gövdesi bir nesne olmalıdır."]}), 400

    raw_full_name = data.get("full_name")
    raw_email = data.get("email")
    raw_password = data.get("password")
    full_name = raw_full_name.strip() if isinstance(raw_full_name, str) else ""
    email = raw_email.strip().lower() if isinstance(raw_email, str) else ""
    password = raw_password if isinstance(raw_password, str) else ""
    accepted_terms = data.get("accepted_terms", data.get("terms", False))
    role = "student"

    errors = []
    if not full_name:
        errors.append("Ad soyad alanı zorunludur.")
    if not email or not EMAIL_PATTERN.match(email):
        errors.append("Geçerli bir e-posta adresi giriniz.")
    elif not is_university_email(email):
        errors.append("Kayıt için üniversite e-posta adresi kullanmalısınız.")
    if len(password) < 8:
        errors.append("Şifre en az 8 karakter olmalıdır.")
    if len(password) > 128:
        errors.append("Şifre en fazla 128 karakter olmalıdır.")
    if accepted_terms not in (True, "true", "on", 1):
        errors.append("Kullanım koşullarını kabul etmelisiniz.")
    if not errors and User.query.filter_by(email=email).first():
        errors.append("Bu e-posta adresi ile zaten bir hesap mevcut.")

    if errors:
        if request.is_json:
            return jsonify({"errors": errors}), 400
        for err in errors:
            flash(err, "error")
        return redirect(url_for("main.register"))

    user = User(
        full_name=full_name,
        email=email,
        password_hash=generate_password_hash(password),
        role=role,
    )
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        if request.is_json:
            return jsonify({"errors": ["Bu e-posta adresi ile zaten bir hesap mevcut."]}), 400
        flash("Bu e-posta adresi ile zaten bir hesap mevcut.", "error")
        return redirect(url_for("main.register"))

    session["user_id"] = user.id
    session["user_role"] = user.role
    session["user_name"] = user.full_name

    if request.is_json:
        return (
            jsonify(
                {
                    "message": "Kayıt başarılı.",
                    "user": {
                        "id": user.id,
                        "full_name": user.full_name,
                        "email": user.email,
                        "role": user.role,
                    },
                }
            ),
            201,
        )

    flash("Hesabınız oluşturuldu ve giriş yapıldı.", "success")
    return redirect(url_for("main.index"))


@auth_bp.post("/login")
def login():
    data = (request.get_json(silent=True) or {}) if request.is_json else request.form
    if not isinstance(data, dict):
        return jsonify({"errors": ["JSON gövdesi bir nesne olmalıdır."]}), 400

    raw_email = data.get("email")
    raw_password = data.get("password")
    email = raw_email.strip().lower() if isinstance(raw_email, str) else ""
    password = raw_password if isinstance(raw_password, str) else ""
    login_role = data.get("login_role")
    if login_role not in (None, "", "student", "club_manager", "coordinator"):
        return jsonify({"error": "Geçersiz hesap türü."}), 400
    ip_address = request.remote_addr or "unknown"
    now = utc_now()

    attempt = LoginAttempt.query.filter_by(ip_address=ip_address, email=email).first()
    if attempt:
        first_attempt = as_aware(attempt.first_attempt_at)
        locked_until = as_aware(attempt.locked_until)
        if first_attempt and now - first_attempt > timedelta(minutes=15):
            attempt.attempt_count = 0
            attempt.first_attempt_at = now
            attempt.locked_until = None
        if locked_until and now < locked_until:
            db.session.commit()
            if request.is_json:
                return jsonify({"error": "Çok fazla giriş denemesi yaptınız. 15 dakika sonra tekrar deneyin."}), 429
            flash("Çok fazla giriş denemesi yaptınız. 15 dakika sonra tekrar deneyin.", "error")
            return redirect(url_for("main.login"))
    else:
        attempt = LoginAttempt(
            ip_address=ip_address,
            email=email,
            attempt_count=0,
            first_attempt_at=now,
        )
        db.session.add(attempt)

    if attempt.attempt_count >= 5:
        if request.is_json:
            return jsonify({"error": "Çok fazla giriş denemesi yaptınız. 15 dakika sonra tekrar deneyin."}), 429
        flash("Çok fazla giriş denemesi yaptınız. 15 dakika sonra tekrar deneyin.", "error")
        return redirect(url_for("main.login"))

    user = User.query.filter_by(email=email).first()
    password_valid = bool(user and user.is_active and check_password_hash(user.password_hash, password))
    if not password_valid:
        attempt.attempt_count += 1
        if attempt.attempt_count >= 5:
            attempt.locked_until = now + timedelta(minutes=15)
        db.session.commit()
        if request.is_json:
            return jsonify({"error": "E-posta veya şifre hatalı."}), 401
        flash("E-posta veya şifre hatalı.", "error")
        return redirect(url_for("main.login"))

    if login_role and user.role != login_role:
        role_names = {
            "student": "öğrenci",
            "club_manager": "kulüp yöneticisi",
            "coordinator": "koordinatör",
        }
        return jsonify({"error": f"Bu hesap {role_names.get(login_role, 'seçilen')} girişine ait değil."}), 403

    session["user_id"] = user.id
    session["user_role"] = user.role
    session["user_name"] = user.full_name
    db.session.delete(attempt)
    db.session.commit()

    if request.is_json:
        return jsonify(
            {
                "message": "Giriş başarılı.",
                "user": {
                    "id": user.id,
                    "full_name": user.full_name,
                    "email": user.email,
                    "role": user.role,
                },
            }
        )

    flash(f"Hoş geldin, {user.full_name}!", "success")
    return redirect(url_for("main.index"))


@auth_bp.post("/logout")
def logout():
    session.clear()
    if request.is_json:
        return jsonify({"message": "Çıkış yapıldı."})
    flash("Çıkış yapıldı.", "success")
    return redirect(url_for("main.index"))


@auth_bp.get("/api/me")
def me():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"authenticated": False, "user": None}), 401

    user = db.session.get(User, user_id)
    if not user or not user.is_active:
        session.clear()
        return jsonify({"authenticated": False, "user": None}), 401

    return jsonify(
        {
            "authenticated": True,
            "user": {
                "id": user.id,
                "full_name": user.full_name,
                "email": user.email,
                "role": user.role,
                "created_at": user.created_at.isoformat(),
            },
        }
    )


@auth_bp.get("/profile")
@login_required
def profile_page():
    user = db.session.get(User, session["user_id"])
    navigation = {
        "student": "student",
        "club_manager": "manager",
        "coordinator": "coordinator",
    }.get(user.role, "student")
    return render_template("profile.html", navigation=navigation, profile_user=user)


@auth_bp.get("/api/profile")
@login_required
def get_profile():
    user = db.session.get(User, session["user_id"])
    return jsonify({
        "user": {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
            "is_active": user.is_active,
            "created_at": user.created_at.isoformat(),
        }
    })


@auth_bp.put("/api/profile")
@login_required
def update_profile():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"errors": ["JSON gövdesi bir nesne olmalıdır."]}), 400

    user = db.session.get(User, session["user_id"])
    errors = []
    if "full_name" in data:
        if not isinstance(data["full_name"], str):
            errors.append("Ad soyad metin olmalıdır.")
        else:
            full_name = data["full_name"].strip()
            if not full_name:
                errors.append("Ad soyad alanı zorunludur.")
            elif len(full_name) > 120:
                errors.append("Ad soyad en fazla 120 karakter olabilir.")
            else:
                user.full_name = full_name
                session["user_name"] = full_name

    if errors:
        db.session.rollback()
        return jsonify({"errors": errors}), 400

    db.session.commit()
    return jsonify({"message": "Profil bilgileriniz güncellendi.", "user": {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
    }})


@auth_bp.put("/api/profile/password")
@login_required
def change_password():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"errors": ["JSON gövdesi bir nesne olmalıdır."]}), 400

    current_password = data.get("current_password")
    new_password = data.get("new_password")
    if not isinstance(current_password, str) or not isinstance(new_password, str):
        return jsonify({"errors": ["Şifre alanları metin olmalıdır."]}), 400

    user = db.session.get(User, session["user_id"])
    if not check_password_hash(user.password_hash, current_password):
        return jsonify({"error": "Mevcut şifreniz hatalı."}), 400
    if len(new_password) < 8:
        return jsonify({"errors": ["Yeni şifre en az 8 karakter olmalıdır."]}), 400
    if len(new_password) > 128:
        return jsonify({"errors": ["Yeni şifre en fazla 128 karakter olmalıdır."]}), 400
    if new_password == current_password:
        return jsonify({"errors": ["Yeni şifre mevcut şifreyle aynı olamaz."]}), 400

    user.password_hash = generate_password_hash(new_password)
    db.session.commit()
    return jsonify({"message": "Şifreniz güncellendi."})


@auth_bp.get("/api/users")
@roles_required("coordinator")
def list_users():
    role = (request.args.get("role") or "").strip()
    query = User.query.filter_by(is_active=True)
    if role:
        if role not in ("student", "club_manager", "coordinator"):
            return jsonify({"errors": ["Geçersiz kullanıcı rolü."]}), 400
        query = query.filter_by(role=role)
    users = query.order_by(User.full_name.asc()).all()
    return jsonify({"users": [{
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
    } for user in users]})
