from datetime import datetime, timezone

from app.extensions import db


class User(db.Model):
    __tablename__ = "users"
    __table_args__ = (
        db.CheckConstraint(
            "role IN ('student', 'club_manager', 'coordinator')",
            name="ck_users_role",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False, default="student")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    managed_clubs = db.relationship("Club", back_populates="manager")
    applications = db.relationship("EventApplication", back_populates="student")


class Club(db.Model):
    __tablename__ = "clubs"
    __table_args__ = (
        db.UniqueConstraint("manager_id", name="uq_clubs_manager"),
        db.UniqueConstraint("name", name="uq_clubs_name"),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    manager_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    president_name = db.Column(db.String(120))
    vice_president_name = db.Column(db.String(120))
    board_members = db.Column(db.JSON, nullable=False, default=list)
    logo_path = db.Column(db.String(255))
    banner_path = db.Column(db.String(255))

    manager = db.relationship("User", back_populates="managed_clubs")
    events = db.relationship("Event", back_populates="club")


class Event(db.Model):
    __tablename__ = "events"
    __table_args__ = (
        db.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')",
            name="ck_events_status",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False)
    location = db.Column(db.String(180), nullable=False)
    starts_at = db.Column(db.DateTime(timezone=True), nullable=False)
    capacity = db.Column(db.Integer)
    status = db.Column(db.String(30), nullable=False, default="pending")
    rejection_reason = db.Column(db.Text)
    club_id = db.Column(db.Integer, db.ForeignKey("clubs.id"), nullable=False)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    club = db.relationship("Club", back_populates="events")
    applications = db.relationship(
        "EventApplication", back_populates="event", cascade="all, delete-orphan"
    )


class EventApplication(db.Model):
    __tablename__ = "event_applications"
    __table_args__ = (
        db.UniqueConstraint("event_id", "student_id", name="uq_event_student"),
        db.CheckConstraint(
            "status IN ('submitted', 'approved', 'rejected')",
            name="ck_event_applications_status",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="submitted")
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    event = db.relationship("Event", back_populates="applications")
    student = db.relationship("User", back_populates="applications")


class LoginAttempt(db.Model):
    __tablename__ = "login_attempts"
    __table_args__ = (
        db.UniqueConstraint("ip_address", "email", name="uq_login_attempt_ip_email"),
    )

    id = db.Column(db.Integer, primary_key=True)
    ip_address = db.Column(db.String(45), nullable=False)
    email = db.Column(db.String(255), nullable=False, index=True)
    attempt_count = db.Column(db.Integer, nullable=False, default=0)
    first_attempt_at = db.Column(db.DateTime(timezone=True), nullable=False)
    locked_until = db.Column(db.DateTime(timezone=True))


class SupportTicket(db.Model):
    __tablename__ = "support_tickets"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False)
    subject = db.Column(db.String(180), nullable=False)
    message = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), nullable=False, default="open")
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class PasswordResetToken(db.Model):
    __tablename__ = "password_reset_tokens"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    token_hash = db.Column(db.String(64), unique=True, nullable=False, index=True)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=False)
    used_at = db.Column(db.DateTime(timezone=True))
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    user = db.relationship("User")


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    action = db.Column(db.String(80), nullable=False)
    target_type = db.Column(db.String(80), nullable=False)
    target_id = db.Column(db.Integer)
    detail = db.Column(db.JSON)
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    actor = db.relationship("User")
