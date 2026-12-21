import smtplib
from email.message import EmailMessage

from flask import Blueprint, current_app, jsonify, render_template, request, session

from app.extensions import db
from app.models import SupportTicket, User
from app.routes.auth import roles_required


support_bp = Blueprint("support", __name__)


@support_bp.get("/support")
def support_page():
    user = None
    if session.get("user_id"):
        user = db.session.get(User, session["user_id"])
    return render_template("support.html", navigation="student", support_user=user)


@support_bp.post("/api/support")
def create_support_ticket():
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"errors": ["JSON gövdesi bir nesne olmalıdır."]}), 400

    raw_name = data.get("name")
    raw_email = data.get("email")
    raw_subject = data.get("subject")
    raw_message = data.get("message")
    name = raw_name.strip() if isinstance(raw_name, str) else ""
    email = raw_email.strip().lower() if isinstance(raw_email, str) else ""
    subject = raw_subject.strip() if isinstance(raw_subject, str) else ""
    message = raw_message.strip() if isinstance(raw_message, str) else ""
    errors = []
    if not name:
        errors.append("Ad soyad alanı zorunludur.")
    elif len(name) > 120:
        errors.append("Ad soyad en fazla 120 karakter olabilir.")
    if "@" not in email or "." not in email:
        errors.append("Geçerli bir e-posta adresi giriniz.")
    elif len(email) > 255:
        errors.append("E-posta en fazla 255 karakter olabilir.")
    if not subject:
        errors.append("Konu alanı zorunludur.")
    elif len(subject) > 180:
        errors.append("Konu en fazla 180 karakter olabilir.")
    if not message:
        errors.append("Destek mesajı zorunludur.")
    elif len(message) > 5000:
        errors.append("Destek mesajı en fazla 5000 karakter olabilir.")
    if errors:
        return jsonify({"errors": errors}), 400

    user_id = session.get("user_id")
    ticket = SupportTicket(
        name=name,
        email=email,
        subject=subject,
        message=message,
        user_id=user_id,
    )
    db.session.add(ticket)
    db.session.commit()

    smtp_host = current_app.config.get("SMTP_HOST")
    email_sent = False
    if smtp_host:
        mail = EmailMessage()
        mail["From"] = current_app.config.get("SMTP_USERNAME") or email
        mail["To"] = current_app.config["SUPPORT_EMAIL"]
        mail["Reply-To"] = email
        mail["Subject"] = f"[EventFlow Destek #{ticket.id}] {subject}"
        mail.set_content(
            f"Ad Soyad: {name}\nE-posta: {email}\n\n{message}"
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
            email_sent = True
        except (smtplib.SMTPException, OSError):
            email_sent = False

    return jsonify({
        "message": "Destek talebiniz kaydedildi.",
        "ticket_id": ticket.id,
        "email_sent": email_sent,
        "mail_to": current_app.config["SUPPORT_EMAIL"],
    }), 201


@support_bp.get("/api/support/tickets")
@roles_required("coordinator")
def list_support_tickets():
    status = (request.args.get("status") or "").strip()
    query = SupportTicket.query
    if status:
        if status not in ("open", "closed"):
            return jsonify({"errors": ["Geçersiz destek talebi durumu."]}), 400
        query = query.filter_by(status=status)
    try:
        page = max(int(request.args.get("page", "1")), 1)
        per_page = min(max(int(request.args.get("per_page", "20")), 1), 100)
    except (TypeError, ValueError):
        return jsonify({"errors": ["Sayfalama parametreleri sayı olmalıdır."]}), 400
    total = query.count()
    tickets = query.order_by(SupportTicket.created_at.desc()).offset((page - 1) * per_page).limit(per_page).all()
    return jsonify({
        "tickets": [{
            "id": ticket.id,
            "name": ticket.name,
            "email": ticket.email,
            "subject": ticket.subject,
            "message": ticket.message,
            "status": ticket.status,
            "created_at": ticket.created_at.isoformat(),
        } for ticket in tickets],
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": max((total + per_page - 1) // per_page, 1),
        },
    })


@support_bp.put("/api/support/tickets/<int:ticket_id>")
@roles_required("coordinator")
def update_support_ticket(ticket_id):
    ticket = db.session.get(SupportTicket, ticket_id)
    if ticket is None:
        return jsonify({"error": "Destek talebi bulunamadı."}), 404
    data = request.get_json(silent=True) or {}
    status = data.get("status") if isinstance(data, dict) else None
    if status not in ("open", "closed"):
        return jsonify({"errors": ["Durum open veya closed olmalıdır."]}), 400
    ticket.status = status
    db.session.commit()
    return jsonify({"message": "Destek talebi güncellendi.", "ticket": {
        "id": ticket.id,
        "status": ticket.status,
    }})
