from functools import wraps
from time import monotonic
import re

from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models import Club, User

auth_bp = Blueprint("auth", __name__)

LOGIN_ATTEMPTS = {}
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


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
    data = request.get_json(silent=True) if request.is_json else request.form

    full_name = (data.get("full_name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    raw_role = (data.get("role") or "student").strip()

    role_map = {
        "student": "student",
        "Öğrenci": "student",
        "club_manager": "club_manager",
        "Kulüp yöneticisi": "club_manager",
    }
    role = role_map.get(raw_role)

    errors = []
    if not full_name:
        errors.append("Ad soyad alanı zorunludur.")
    if not email or not EMAIL_PATTERN.match(email):
        errors.append("Geçerli bir e-posta adresi giriniz.")
    if len(password) < 8:
        errors.append("Şifre en az 8 karakter olmalıdır.")
    if not role:
        errors.append("Geçerli bir hesap türü seçiniz.")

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
    db.session.flush()

    if role == "club_manager":
        default_club = Club(
            name=f"{full_name} Topluluğu",
            description="Varsayılan öğrenci kulübü profili",
            manager_id=user.id,
        )
        db.session.add(default_club)

    db.session.commit()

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
    data = request.get_json(silent=True) if request.is_json else request.form

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    now = monotonic()
    attempt_key = (request.remote_addr or "unknown", email)
    attempts, first_attempt = LOGIN_ATTEMPTS.get(attempt_key, (0, now))
    if now - first_attempt > 900:
        attempts, first_attempt = 0, now
    attempts += 1
    LOGIN_ATTEMPTS[attempt_key] = (attempts, first_attempt)
    if attempts > 5:
        if request.is_json:
            return jsonify({"error": "Çok fazla giriş denemesi yaptınız. 15 dakika sonra tekrar deneyin."}), 429
        flash("Çok fazla giriş denemesi yaptınız. 15 dakika sonra tekrar deneyin.", "error")
        return redirect(url_for("main.login"))

    user = User.query.filter_by(email=email).first()
    if not user or not user.is_active or not check_password_hash(user.password_hash, password):
        if request.is_json:
            return jsonify({"error": "E-posta veya şifre hatalı."}), 401
        flash("E-posta veya şifre hatalı.", "error")
        return redirect(url_for("main.login"))

    session["user_id"] = user.id
    session["user_role"] = user.role
    session["user_name"] = user.full_name
    LOGIN_ATTEMPTS.pop(attempt_key, None)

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
