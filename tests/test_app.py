from datetime import datetime, timezone
import re

from werkzeug.security import generate_password_hash

from app import create_app


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SQLALCHEMY_TRACK_MODIFICATIONS = False


def make_app():
    app = create_app(TestConfig)
    with app.app_context():
        from app.extensions import db
        db.drop_all()
        db.create_all()
    return app


def test_homepage_loads():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        response = app.test_client().get("/")
        assert response.status_code == 200
        assert b"EventFlow" in response.data
        db.drop_all()


def test_register_login_and_me():
    app = make_app()
    client = app.test_client()

    response = client.post("/register", json={
        "full_name": "Test Öğrenci",
        "email": "student@test.local",
        "password": "Secret123",
        "role": "student",
    })
    assert response.status_code == 201

    me = client.get("/api/me")
    assert me.status_code == 200
    assert me.json["user"]["full_name"] == "Test Öğrenci"


def test_event_review_application_and_dashboard():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import Club, Event, User

        coordinator = User(full_name="Koordinatör", email="coordinator@test.local", password_hash=generate_password_hash("Secret123"), role="coordinator")
        manager = User(full_name="Kulüp Yöneticisi", email="manager@test.local", password_hash=generate_password_hash("Secret123"), role="club_manager")
        student = User(full_name="Öğrenci", email="student2@test.local", password_hash=generate_password_hash("Secret123"), role="student")
        db.session.add_all([coordinator, manager, student])
        db.session.flush()

        club = Club(name="Test Kulübü", description="Test", manager_id=manager.id)
        db.session.add(club)
        db.session.flush()

        event = Event(title="Test Etkinliği", description="Açıklama", location="Salon", starts_at=datetime.now(timezone.utc), capacity=1, status="pending", club_id=club.id)
        db.session.add(event)
        db.session.commit()
        event_id = event.id

    client = app.test_client()

    client.post("/login", json={"email": "coordinator@test.local", "password": "Secret123"})
    review = client.post(f"/api/events/{event_id}/review", json={"status": "approved"})
    assert review.status_code == 200

    client.post("/logout", json={})
    client.post("/login", json={"email": "student2@test.local", "password": "Secret123"})

    apply = client.post(f"/api/events/{event_id}/apply")
    assert apply.status_code == 201

    duplicate = client.post(f"/api/events/{event_id}/apply")
    assert duplicate.status_code == 400

    summary = client.get("/api/dashboard/summary")
    assert summary.status_code == 200
    assert summary.json["total_applications"] == 1


def test_event_crud_roles_and_capacity():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import Club, Event, EventApplication, User

        coordinator = User(full_name="Koordinatör", email="coordinator2@test.local", password_hash=generate_password_hash("Secret123"), role="coordinator")
        manager = User(full_name="Kulüp Yöneticisi", email="manager2@test.local", password_hash=generate_password_hash("Secret123"), role="club_manager")
        other_manager = User(full_name="Diğer Kulüp", email="manager3@test.local", password_hash=generate_password_hash("Secret123"), role="club_manager")
        student1 = User(full_name="Öğrenci 1", email="student3@test.local", password_hash=generate_password_hash("Secret123"), role="student")
        student2 = User(full_name="Öğrenci 2", email="student4@test.local", password_hash=generate_password_hash("Secret123"), role="student")
        db.session.add_all([coordinator, manager, other_manager, student1, student2])
        db.session.flush()

        club = Club(name="Ana Kulüp", description="Test", manager_id=manager.id)
        other_club = Club(name="Diğer Kulüp", description="Test", manager_id=other_manager.id)
        db.session.add_all([club, other_club])
        db.session.flush()

        event = Event(title="Kontenjanlı Etkinlik", description="Açıklama", location="Salon", starts_at=datetime.now(timezone.utc), capacity=1, status="approved", club_id=club.id)
        db.session.add(event)
        db.session.commit()
        event_id = event.id

    client = app.test_client()

    unauthenticated = client.get("/api/events")
    assert unauthenticated.status_code == 200
    assert len(unauthenticated.json["events"]) == 1

    client.post("/login", json={"email": "student3@test.local", "password": "Secret123"})
    first_apply = client.post(f"/api/events/{event_id}/apply")
    assert first_apply.status_code == 201

    application_id = first_apply.json["application"]["id"]
    duplicate = client.post(f"/api/events/{event_id}/apply")
    assert duplicate.status_code == 400

    client.post("/logout", json={})
    client.post("/login", json={"email": "manager2@test.local", "password": "Secret123"})
    approve = client.post(f"/api/applications/{application_id}/status", json={"status": "approved"})
    assert approve.status_code == 200

    client.post("/logout", json={})
    client.post("/login", json={"email": "student4@test.local", "password": "Secret123"})
    full = client.post(f"/api/events/{event_id}/apply")
    assert full.status_code == 400

    client.post("/logout", json={})
    client.post("/login", json={"email": "manager3@test.local", "password": "Secret123"})
    forbidden = client.delete(f"/api/events/{event_id}")
    assert forbidden.status_code == 403


def test_event_update_and_application_listing():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import Club, Event, EventApplication, User

        manager = User(full_name="Kulüp", email="manager4@test.local", password_hash=generate_password_hash("Secret123"), role="club_manager")
        student = User(full_name="Öğrenci", email="student5@test.local", password_hash=generate_password_hash("Secret123"), role="student")
        db.session.add_all([manager, student])
        db.session.flush()
        club = Club(name="Güncelleme Kulübü", description="Test", manager_id=manager.id)
        db.session.add(club)
        db.session.flush()
        event = Event(title="Eski Başlık", description="Eski Açıklama", location="Eski Salon", starts_at=datetime.now(timezone.utc), capacity=20, status="pending", club_id=club.id)
        db.session.add(event)
        db.session.flush()
        application = EventApplication(event_id=event.id, student_id=student.id, status="submitted")
        db.session.add(application)
        db.session.commit()
        event_id = event.id

    client = app.test_client()
    client.post("/login", json={"email": "manager4@test.local", "password": "Secret123"})

    update = client.put(f"/api/events/{event_id}", json={"title": "Yeni Başlık", "capacity": 25})
    assert update.status_code == 200
    assert update.json["event"]["title"] == "Yeni Başlık"

    applications = client.get(f"/api/events/{event_id}/applications")
    assert applications.status_code == 200
    assert len(applications.json["applications"]) == 1

    dashboard = client.get("/api/dashboard/summary")
    assert dashboard.status_code == 200
    assert dashboard.json["total_events"] == 1

    client.post("/logout", json={})
    forbidden = client.get(f"/api/events/{event_id}/applications")
    assert forbidden.status_code == 401


def test_html_csrf_logout_post_and_invalid_email():
    app = make_app()
    client = app.test_client()

    register_page = client.get("/register")
    assert register_page.status_code == 200
    html = register_page.get_data(as_text=True)
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match

    missing_token = client.post("/register", data={
        "full_name": "Geçersiz",
        "email": "invalid-email",
        "password": "Secret123",
        "role": "student",
    })
    assert missing_token.status_code == 403

    invalid_email = client.post("/register", data={
        "full_name": "Geçersiz",
        "email": "invalid-email",
        "password": "Secret123",
        "role": "student",
        "csrf_token": match.group(1),
    })
    assert invalid_email.status_code == 302

    get_logout = client.get("/logout")
    assert get_logout.status_code == 405


def test_invalid_club_id_is_rejected():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import Club, User

        coordinator = User(
            full_name="Koordinatör",
            email="coordinator-club@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="coordinator",
        )
        db.session.add(coordinator)
        db.session.flush()
        db.session.add(Club(name="Geçerli Kulüp", description="Test", manager_id=coordinator.id))
        db.session.commit()

    client = app.test_client()
    client.post("/login", json={
        "email": "coordinator-club@test.local",
        "password": "Secret123",
    })

    response = client.post("/api/events", json={
        "title": "Test Etkinliği",
        "description": "Açıklama",
        "location": "Salon",
        "starts_at": "2027-01-10T10:00:00",
        "capacity": 20,
        "club_id": 999,
    })

    assert response.status_code == 400
    assert response.json["errors"]


def test_inactive_user_cannot_use_api_me():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import User

        user = User(
            full_name="Pasif Kullanıcı",
            email="inactive@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="student",
            is_active=False,
        )
        db.session.add(user)
        db.session.commit()

    client = app.test_client()
    client.post("/login", json={
        "email": "inactive@test.local",
        "password": "Secret123",
    })

    me = client.get("/api/me")
    assert me.status_code == 401
