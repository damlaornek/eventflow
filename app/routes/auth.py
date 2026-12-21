from functools import wraps
from datetime import datetime, timedelta, timezone
import re
import hashlib
import secrets
import smtplib
from email.message import EmailMessage

from flask import current_app
from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models import AuditLog, LoginAttempt, PasswordResetToken, User

auth_bp = Blueprint("auth", __name__)

EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def audit(actor_id, action, target_type, target_id=None, detail=None):
    db.session.add(AuditLog(
        actor_id=actor_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        detail=detail,
    ))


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


@auth_bp.post("/api/password-reset/request")
def request_password_reset():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"errors": ["JSON gövdesi bir nesne olmalıdır."]}), 400
    raw_email = data.get("email")
    if not isinstance(raw_email, str):
        return jsonify({"errors": ["E-posta metin olmalıdır."]}), 400
    email = raw_email.strip().lower()
    user = User.query.filter_by(email=email).first()

    if user and user.is_active:
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        PasswordResetToken.query.filter_by(user_id=user.id, used_at=None).delete()
        db.session.add(PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=utc_now() + timedelta(hours=1),
        ))
        db.session.commit()
        reset_url = url_for("auth.complete_password_reset", token=raw_token, _external=True)
        smtp_host = current_app.config.get("SMTP_HOST")
        if smtp_host:
            mail = EmailMessage()
            mail["From"] = current_app.config.get("SMTP_USERNAME") or "noreply@eventflow.local"
            mail["To"] = user.email
            mail["Subject"] = "EventFlow şifre sıfırlama"
            mail.set_content(
                "Şifrenizi sıfırlamak için bu bağlantıyı kullanın:\n"
                f"{reset_url}\n\nBu bağlantı 1 saat geçerlidir."
            )
            try:
                with smtplib.SMTP(
                    smtp_host,
                    current_app.config["SMTP_PORT"],
                    timeout=10,
                ) as server:
                    if current_app.config["SMTP_USE_TLS"]:
                        server.starttls()
                    if current_app.config.get("SMTP_USERNAME"):
                        server.login(
                            current_app.config["SMTP_USERNAME"],
                            current_app.config["SMTP_PASSWORD"] or "",
                        )
                    server.send_message(mail)
            except (smtplib.SMTPException, OSError):
                pass
    else:
        reset_url = None

    return jsonify({
        "message": "Eğer hesap kayıtlıysa şifre sıfırlama bağlantısı gönderildi.",
        "reset_url": reset_url if current_app.testing else None,
    })


@auth_bp.get("/password-reset")
def password_reset_page():
    return render_template("auth/password_reset.html")


@auth_bp.get("/password-reset/<token>")
def complete_password_reset(token):
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    reset = PasswordResetToken.query.filter_by(token_hash=token_hash).first()
    now = utc_now()
    if not reset or reset.used_at or as_aware(reset.expires_at) <= now:
        return render_template("auth/password_reset_invalid.html"), 400
    return render_template("auth/password_reset_confirm.html", token=token)


@auth_bp.post("/api/password-reset/confirm")
def confirm_password_reset():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"errors": ["JSON gövdesi bir nesne olmalıdır."]}), 400
    token = data.get("token")
    password = data.get("password")
    if not isinstance(token, str) or not isinstance(password, str):
        return jsonify({"errors": ["Geçersiz sıfırlama bilgisi."]}), 400
    if len(password) < 8 or len(password) > 128:
        return jsonify({"errors": ["Şifre 8-128 karakter arasında olmalıdır."]}), 400

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    reset = PasswordResetToken.query.filter_by(token_hash=token_hash).first()
    if not reset or reset.used_at or as_aware(reset.expires_at) <= utc_now():
        return jsonify({"error": "Şifre sıfırlama bağlantısı geçersiz veya süresi dolmuş."}), 400

    reset.used_at = utc_now()
    reset.user.password_hash = generate_password_hash(password)
    db.session.commit()
    audit(reset.user_id, "password_reset", "user", reset.user_id)
    db.session.commit()
    return jsonify({"message": "Şifreniz sıfırlandı. Yeni şifrenizle giriş yapabilirsiniz."})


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




@auth_bp.get("/api/users")
@roles_required("coordinator")
def list_users():
    role = (request.args.get("role") or "").strip()
    include_inactive = (request.args.get("include_inactive") or "").lower() == "true"
    query = User.query
    if not include_inactive:
        query = query.filter_by(is_active=True)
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
        "is_active": user.is_active,
    } for user in users]})


@auth_bp.put("/api/users/<int:user_id>/status")
@roles_required("coordinator")
def update_user_status(user_id):
    target = db.session.get(User, user_id)
    if target is None:
        return jsonify({"error": "Kullanıcı bulunamadı."}), 404
    data = request.get_json(silent=True) or {}
    is_active = data.get("is_active") if isinstance(data, dict) else None
    if not isinstance(is_active, bool):
        return jsonify({"errors": ["is_active boolean olmalıdır."]}), 400
    current_user_id = session.get("user_id")
    if target.id == current_user_id and not is_active:
        return jsonify({"error": "Kendi koordinatör hesabınızı pasife alamazsınız."}), 400
    target.is_active = is_active
    db.session.commit()
    audit(current_user_id, "update_user_status", "user", target.id, {
        "is_active": is_active,
    })
    db.session.commit()
    return jsonify({"message": "Kullanıcı durumu güncellendi.", "user": {
        "id": target.id,
        "is_active": target.is_active,
    }})


@auth_bp.get("/api/audit")
@roles_required("coordinator")
def list_audit_logs():
    try:
        limit = min(max(int(request.args.get("limit", "100")), 1), 500)
    except (TypeError, ValueError):
        return jsonify({"errors": ["Limit geçerli bir sayı olmalıdır."]}), 400
    logs = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(limit).all()
    return jsonify({"logs": [{
        "id": log.id,
        "actor_name": log.actor.full_name if log.actor else "Sistem",
        "action": log.action,
        "target_type": log.target_type,
        "target_id": log.target_id,
        "detail": log.detail,
        "created_at": log.created_at.isoformat(),
    } for log in logs]})
