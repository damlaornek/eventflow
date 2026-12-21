"""Member 3 acceptance tests: isolated database, real API requests and sessions."""
from datetime import datetime, timedelta
import os
from pathlib import Path
import subprocess
import sys
import shutil

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from app.extensions import db
from app.models import Club, User


@pytest.fixture
def release_app(tmp_path):
    class Config:
        TESTING = True
        SECRET_KEY = "release-test-only"
        SQLALCHEMY_DATABASE_URI = "sqlite://"
        SQLALCHEMY_TRACK_MODIFICATIONS = False
        UNIVERSITY_EMAIL_DOMAIN = "test.local"
        INSTANCE_PATH = str(tmp_path)

    app = create_app(Config)
    with app.app_context():
        for name, role in [("student", "student"), ("second", "student"),
                           ("manager", "club_manager"), ("other", "club_manager"),
                           ("coordinator", "coordinator")]:
            db.session.add(User(full_name=name, email=f"{name}@test.local",
                                password_hash=generate_password_hash("TestPass123!"), role=role))
        db.session.flush()
        for name in ("manager", "other"):
            user = User.query.filter_by(email=f"{name}@test.local").one()
            db.session.add(Club(name=f"{name} club", manager_id=user.id))
        db.session.commit()
    yield app
    with app.app_context():
        db.session.remove()
        db.engine.dispose()


def sign_in(app, name):
    client = app.test_client()
    response = client.post("/login", json={"email": f"{name}@test.local", "password": "TestPass123!"})
    assert response.status_code == 200
    return client


def new_event(manager):
    response = manager.post("/api/events", json={
        "title": "Release acceptance", "description": "Integration test",
        "location": "Test hall", "capacity": 1,
        "starts_at": (datetime.now() + timedelta(days=7)).isoformat(),
    })
    assert response.status_code == 201
    return response.json["event"]["id"]


def test_complete_release_flow_and_capacity(release_app):
    manager = sign_in(release_app, "manager")
    coordinator = sign_in(release_app, "coordinator")
    student = sign_in(release_app, "student")
    second = sign_in(release_app, "second")
    other = sign_in(release_app, "other")
    event_id = new_event(manager)
    assert student.get(f"/api/events/{event_id}").status_code == 403
    assert manager.post(f"/api/events/{event_id}/review", json={"status": "approved"}).status_code == 403
    assert coordinator.post(f"/api/events/{event_id}/review", json={"status": "approved"}).status_code == 200
    assert student.get(f"/events/{event_id}").status_code == 200
    applied = student.post(f"/api/events/{event_id}/apply", json={})
    assert applied.status_code == 201
    application_id = applied.json["application"]["id"]
    assert applied.json["application"]["status"] == "submitted"
    assert student.post(f"/api/events/{event_id}/apply", json={}).status_code == 400
    pending = second.post(f"/api/events/{event_id}/apply", json={})
    assert pending.status_code == 201  # Pending applications do not reserve seats.
    review_url = f"/api/applications/{application_id}/status"
    assert student.post(review_url, json={"status": "approved"}).status_code == 403
    assert other.post(review_url, json={"status": "approved"}).status_code == 403
    assert manager.post(review_url, json={"status": "approved"}).status_code == 200
    second_url = f"/api/applications/{pending.json['application']['id']}/status"
    assert coordinator.post(second_url, json={"status": "approved"}).status_code == 400
    result = student.get("/api/my-applications").json["applications"]
    assert len(result) == 1 and result[0]["status"] == "approved"
    assert student.get("/api/dashboard/summary").json["approved_applications"] == 1
    assert student.get("/student/applications").status_code == 200
    assert manager.get("/manager/applications").status_code == 200
    assert coordinator.get("/coordinator/events").status_code == 200
    assert manager.post(review_url, json={"status": "rejected"}).status_code == 200
    assert coordinator.post(second_url, json={"status": "approved"}).status_code == 200
    assert student.get("/api/my-applications").json["applications"][0]["status"] == "rejected"
    assert manager.delete(f"/api/events/{event_id}").status_code == 200
    assert student.get("/api/my-applications").json["applications"] == []


@pytest.mark.parametrize("value", [123, ["reason"], {"reason": "text"}])
def test_review_reason_type_returns_validation_error(release_app, value):
    event_id = new_event(sign_in(release_app, "manager"))
    response = sign_in(release_app, "coordinator").post(
        f"/api/events/{event_id}/review", json={"status": "rejected", "rejection_reason": value})
    assert response.status_code == 400


@pytest.mark.parametrize("value", [123, ["email"], {"email": "text"}])
def test_password_reset_email_type_returns_validation_error(release_app, value):
    response = release_app.test_client().post("/api/password-reset/request", json={"email": value})
    assert response.status_code == 400


def test_audit_invalid_limit_returns_validation_error(release_app):
    assert sign_in(release_app, "coordinator").get("/api/audit?limit=abc").status_code == 400


def test_cookie_policy_and_request_limit(release_app):
    assert release_app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert release_app.config["MAX_CONTENT_LENGTH"] == 2 * 1024 * 1024
    response = release_app.test_client().post(
        "/register", data=b"x" * (2 * 1024 * 1024 + 1), content_type="application/json")
    assert response.status_code == 413


def test_inactive_manager_cannot_read_private_events(release_app):
    client = sign_in(release_app, "manager")
    event_id = new_event(client)
    with release_app.app_context():
        User.query.filter_by(email="manager@test.local").one().is_active = False
        db.session.commit()
    assert client.get(f"/api/events/{event_id}").status_code == 403
    assert client.get("/api/events").json["events"] == []


def test_health_and_instance_path(release_app, tmp_path):
    assert Path(release_app.instance_path) == tmp_path
    response = release_app.test_client().get("/healthz")
    assert response.status_code == 200
    assert response.json == {"status": "ok"}


def test_official_club_logo_is_used_by_pages_and_api(release_app):
    with release_app.app_context():
        club = Club(name="Akut Kulübü")
        club_without_specific_logo = Club(name="Yeniler Kulübü")
        db.session.add(club)
        db.session.add(club_without_specific_logo)
        db.session.commit()
        club_id = club.id
        fallback_club_id = club_without_specific_logo.id

    client = release_app.test_client()
    image_url = "/static/images/clubs/akut-kulubu.jpg"
    listing = client.get("/clubs")
    assert listing.status_code == 200
    assert f'src="{image_url}"' in listing.get_data(as_text=True)
    profile = client.get(f"/clubs/{club_id}")
    assert image_url in profile.get_data(as_text=True)

    api_clubs = client.get("/api/clubs?page=1&per_page=100").json["clubs"]
    official_club = next(item for item in api_clubs if item["id"] == club_id)
    assert official_club["logo_url"] == image_url
    assert client.get(image_url).status_code == 200

    fallback_profile = client.get(f"/clubs/{fallback_club_id}")
    assert 'club-profile-hero__emblem">Y</span>' in fallback_profile.get_data(as_text=True)
    fallback_club = next(item for item in api_clubs if item["id"] == fallback_club_id)
    assert fallback_club["logo_url"] is None

    club_without_official_image = next(item for item in api_clubs if item["name"] == "manager club")
    assert club_without_official_image["logo_url"] is None


@pytest.mark.parametrize("url", ["postgres://user:pass@localhost/db", "postgresql://user:pass@localhost/db"])
def test_postgres_url_selects_installed_driver(url):
    from config import normalize_database_url
    assert normalize_database_url(url) == "postgresql+psycopg://user:pass@localhost/db"


def test_dotenv_loaded_before_config(tmp_path):
    (tmp_path / ".env").write_text("UNIVERSITY_EMAIL_DOMAIN=dotenv.test\n", encoding="utf-8")
    env = dict(os.environ)
    env.pop("UNIVERSITY_EMAIL_DOMAIN", None)
    env.pop("PYTHON_DOTENV_DISABLED", None)
    root = Path(__file__).resolve().parents[1]
    shutil.copyfile(root / "config.py", tmp_path / "config.py")
    code = "from config import Config; print(Config.UNIVERSITY_EMAIL_DOMAIN)"
    env["PYTHONPATH"] = str(tmp_path)
    result = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env=env,
                            capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "dotenv.test"


def test_production_refuses_default_secret():
    class Config:
        ENVIRONMENT = "production"
        SECRET_KEY = "dev-only-change-me"
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app(Config)
