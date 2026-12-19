from pathlib import Path
import secrets
from urllib.parse import urlsplit

from flask import Flask, abort, request, session

from config import Config
from app.extensions import db, migrate

def create_app(config_class=Config):
    instance_path = getattr(config_class, "INSTANCE_PATH", None)
    app = Flask(__name__, instance_relative_config=True, instance_path=instance_path)
    app.config.from_object(config_class)
    app.config.setdefault("SESSION_COOKIE_HTTPONLY", True)
    if app.config.get("SESSION_COOKIE_SAMESITE") is None:
        app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config.setdefault("SESSION_COOKIE_SECURE", False)
    if app.config.get("MAX_CONTENT_LENGTH") is None:
        app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024
    app.config.setdefault("SUPPORT_EMAIL", "destek@anadolu.edu.tr")
    app.config.setdefault("SMTP_PORT", 587)
    app.config.setdefault("SMTP_USE_TLS", True)

    if not app.config.get("SECRET_KEY") or app.config["SECRET_KEY"] in (
        "dev-only-change-me",
        "change-this-for-local-development",
        "change-this-to-a-random-secret-before-running",
    ):
        if app.config.get("ENVIRONMENT") == "production":
            raise RuntimeError("Production requires an explicit SECRET_KEY.")
        app.config["SECRET_KEY"] = secrets.token_hex(32)

    @app.before_request
    def protect_html_forms():
        if request.endpoint == "clubs.upload_club_images":
            # Logo (1 MiB) + banner (3 MiB), with room for multipart headers.
            request.max_content_length = 5 * 1024 * 1024
        if request.method not in ("POST", "PUT", "PATCH", "DELETE"):
            return None
        origin = request.headers.get("Origin")
        if origin:
            origin_host = urlsplit(origin).netloc
            if origin_host and origin_host.casefold() != request.host.casefold():
                abort(403)
        if request.is_json or request.path.startswith("/api/"):
            return None
        token = session.get("csrf_token")
        submitted = request.form.get("csrf_token")
        if not token or not submitted or not secrets.compare_digest(token, submitted):
            abort(403)
        return None

    @app.context_processor
    def csrf_context():
        token = session.setdefault("csrf_token", secrets.token_hex(32))
        return {"csrf_token": token}

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)

    from app import models  # noqa: F401
    from app.routes.main import main_bp
    from app.routes.auth import auth_bp
    from app.routes.events import events_bp
    from app.routes.applications import applications_bp
    from app.routes.clubs import clubs_bp
    from app.routes.event_pages import event_pages_bp
    from app.routes.dashboard_pages import dashboard_pages_bp
    from app.routes.support import support_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(events_bp)
    app.register_blueprint(event_pages_bp)
    app.register_blueprint(clubs_bp)
    app.register_blueprint(applications_bp)
    app.register_blueprint(dashboard_pages_bp)
    app.register_blueprint(support_bp)

    with app.app_context():
        db.create_all()
        from app.schema import upgrade_club_manager_schema
        from app.schema import upgrade_account_and_club_schema

        upgrade_club_manager_schema(db.engine)
        upgrade_account_and_club_schema(db.engine)

    return app
