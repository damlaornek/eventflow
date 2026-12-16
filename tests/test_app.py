from datetime import datetime, timezone
import re

import pytest
from sqlalchemy.exc import IntegrityError
from werkzeug.security import generate_password_hash

from app import create_app


class TestConfig:
    TESTING = True
    SECRET_KEY = "test-secret"
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UNIVERSITY_EMAIL_DOMAIN = "test.local"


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
        "accepted_terms": True,
    })
    assert response.status_code == 201
    assert response.json["user"]["role"] == "student"

    me = client.get("/api/me")
    assert me.status_code == 200
    assert me.json["user"]["full_name"] == "Test Öğrenci"
    assert me.json["user"]["role"] == "student"


def test_registration_cannot_choose_club_manager_role():
    app = make_app()
    client = app.test_client()

    response = client.post("/register", json={
        "full_name": "Yetki Denemesi",
        "email": "manager-attempt@test.local",
        "password": "Secret123",
        "role": "club_manager",
        "accepted_terms": True,
    })

    assert response.status_code == 201
    assert response.json["user"]["role"] == "student"


def test_coordinator_can_import_assign_and_revoke_one_club_manager():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import Club, User

        coordinators = [
            User(full_name="Birinci Koordinatör", email="coordinator-a@test.local",
                 password_hash=generate_password_hash("Secret123"), role="coordinator"),
            User(full_name="İkinci Koordinatör", email="coordinator-b@test.local",
                 password_hash=generate_password_hash("Secret123"), role="coordinator"),
        ]
        student = User(full_name="Kulüp Adayı", email="club-candidate@test.local",
                       password_hash=generate_password_hash("Secret123"), role="student")
        db.session.add_all([*coordinators, student])
        db.session.commit()
        student_id = student.id

    client = app.test_client()

    login = client.post("/login", json={
        "email": "coordinator-a@test.local",
        "password": "Secret123",
    })
    assert login.status_code == 200

    imported = client.post("/api/clubs/import", json={
        "clubs": [
            {"name": "Resmî Kulüp 1", "description": "Anadolu Üniversitesi kulüp kaydı"},
            {"name": "Resmî Kulüp 2", "description": "Anadolu Üniversitesi kulüp kaydı"},
        ],
    })
    assert imported.status_code == 200
    assert imported.json["created"] == 2

    clubs = client.get("/api/clubs")
    club_id = next(club["id"] for club in clubs.json["clubs"] if club["name"] == "Resmî Kulüp 1")

    assigned = client.post(f"/api/clubs/{club_id}/manager", json={"user_id": student_id})
    assert assigned.status_code == 200
    assert assigned.json["club"]["manager_id"] == student_id

    client.post("/logout", json={})
    second_login = client.post("/login", json={
        "email": "coordinator-b@test.local",
        "password": "Secret123",
    })
    assert second_login.status_code == 200

    revoked = client.delete(f"/api/clubs/{club_id}/manager")
    assert revoked.status_code == 200
    assert revoked.json["club"]["manager_id"] is None

    client.post("/logout", json={})
    client.post("/login", json={
        "email": "club-candidate@test.local",
        "password": "Secret123",
    })
    me = client.get("/api/me")
    assert me.json["user"]["role"] == "student"


def test_club_import_accepts_csv_and_is_case_insensitive():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import User

        coordinator = User(
            full_name="Koordinatör",
            email="csv-coordinator@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="coordinator",
        )
        db.session.add(coordinator)
        db.session.commit()

    client = app.test_client()
    client.post("/login", json={
        "email": "csv-coordinator@test.local",
        "password": "Secret123",
    })

    response = client.post(
        "/api/clubs/import",
        data="name,description\nKültür Kulübü,Açıklama\n",
        content_type="text/csv",
    )
    assert response.status_code == 200
    assert response.json["created"] == 1

    duplicate = client.post(
        "/api/clubs/import",
        data="name,description\nKÜLTÜR KULÜBÜ,Yeni açıklama\n",
        content_type="text/csv",
    )
    assert duplicate.status_code == 200
    assert duplicate.json["created"] == 0
    assert duplicate.json["updated"] == 1


def test_club_manager_can_only_edit_their_own_club():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import Club, User

        manager = User(
            full_name="Kulüp Yöneticisi",
            email="club-edit-manager@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="club_manager",
        )
        other_manager = User(
            full_name="Diğer Yönetici",
            email="club-edit-other@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="club_manager",
        )
        db.session.add_all([manager, other_manager])
        db.session.flush()
        own_club = Club(name="Kendi Kulübü", manager_id=manager.id)
        other_club = Club(name="Başka Kulüp", manager_id=other_manager.id)
        db.session.add_all([own_club, other_club])
        db.session.commit()
        own_club_id = own_club.id
        other_club_id = other_club.id

    client = app.test_client()
    client.post("/login", json={
        "email": "club-edit-manager@test.local",
        "password": "Secret123",
    })

    own_update = client.put(
        f"/api/clubs/{own_club_id}",
        json={"name": "Yeni Kulüp Adı", "description": "Düzenlendi"},
    )
    assert own_update.status_code == 200
    assert own_update.json["club"]["name"] == "Yeni Kulüp Adı"

    forbidden = client.put(
        f"/api/clubs/{other_club_id}",
        json={"name": "Yetkisiz Değişiklik"},
    )
    assert forbidden.status_code == 403

    manager_change = client.put(
        f"/api/clubs/{own_club_id}",
        json={"manager_id": other_club_id},
    )
    assert manager_change.status_code == 403


def test_legacy_sqlite_club_schema_supports_unassigned_unique_managers():
    from sqlalchemy import create_engine, inspect

    from app.schema import upgrade_club_manager_schema

    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TABLE users (id INTEGER PRIMARY KEY, full_name VARCHAR(120) NOT NULL)"
        )
        connection.exec_driver_sql(
            "CREATE TABLE clubs ("
            "id INTEGER PRIMARY KEY, name VARCHAR(150) NOT NULL, description TEXT, "
            "manager_id INTEGER NOT NULL REFERENCES users(id))"
        )
        connection.exec_driver_sql(
            "CREATE TABLE events (id INTEGER PRIMARY KEY, club_id INTEGER REFERENCES clubs(id))"
        )
        connection.exec_driver_sql("INSERT INTO users VALUES (1, 'Yönetici')")
        connection.exec_driver_sql(
            "INSERT INTO clubs VALUES (1, 'Eski Kulüp', NULL, 1)"
        )
        connection.exec_driver_sql("INSERT INTO events VALUES (1, 1)")

    upgrade_club_manager_schema(engine)

    manager_column = next(
        column for column in inspect(engine).get_columns("clubs")
        if column["name"] == "manager_id"
    )
    assert manager_column["nullable"] is True
    with engine.begin() as connection:
        connection.exec_driver_sql("INSERT INTO clubs (name) VALUES ('Yeni Kulüp')")
        assert connection.exec_driver_sql(
            "SELECT club_id FROM events WHERE id = 1"
        ).scalar_one() == 1
    with pytest.raises(IntegrityError):
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "INSERT INTO clubs (name, manager_id) VALUES ('Üçüncü Kulüp', 1)"
            )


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
        event = Event(title="Eski Başlık", description="Eski Açıklama", location="Eski Salon", starts_at=datetime.now(timezone.utc), capacity=20, status="approved", club_id=club.id)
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
    assert update.json["event"]["status"] == "pending"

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
        "terms": "on",
    })
    assert missing_token.status_code == 403

    invalid_email = client.post("/register", data={
        "full_name": "Geçersiz",
        "email": "invalid-email",
        "password": "Secret123",
        "role": "student",
        "csrf_token": match.group(1),
        "terms": "on",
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


def test_club_pages_use_database_clubs_and_approved_events():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import Club, Event

        club = Club(name="Veri Tabanı Kulübü", description="Gerçek kulüp kaydı")
        db.session.add(club)
        db.session.flush()
        db.session.add_all([
            Event(
                title="Onaylı Etkinlik",
                description="Açıklama",
                location="Salon",
                starts_at=datetime(2027, 1, 10, 10, 0, tzinfo=timezone.utc),
                capacity=20,
                status="approved",
                club_id=club.id,
            ),
            Event(
                title="Bekleyen Etkinlik",
                description="Açıklama",
                location="Salon",
                starts_at=datetime(2027, 1, 11, 10, 0, tzinfo=timezone.utc),
                capacity=20,
                status="pending",
                club_id=club.id,
            ),
        ])
        db.session.commit()
        club_id = club.id

    client = app.test_client()
    listing = client.get("/clubs")
    assert listing.status_code == 200
    assert "Veri Tabanı Kulübü" in listing.get_data(as_text=True)

    detail = client.get(f"/clubs/{club_id}")
    assert detail.status_code == 200
    html = detail.get_data(as_text=True)
    assert "Onaylı Etkinlik" in html
    assert "Bekleyen Etkinlik" not in html


def test_registration_requires_terms_and_university_email():
    app = make_app()
    client = app.test_client()

    missing_terms = client.post("/register", json={
        "full_name": "Koşul Eksik",
        "email": "terms@test.local",
        "password": "Secret123",
        "accepted_terms": False,
    })
    assert missing_terms.status_code == 400

    wrong_domain = client.post("/register", json={
        "full_name": "Yanlış Alan",
        "email": "wrong@gmail.com",
        "password": "Secret123",
        "accepted_terms": True,
    })
    assert wrong_domain.status_code == 400


def test_failed_logins_are_persistently_locked():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import LoginAttempt, User

        db.session.add(User(
            full_name="Kilitleme Kullanıcısı",
            email="lock@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="student",
        ))
        db.session.commit()

    client = app.test_client()
    for _ in range(5):
        response = client.post("/login", json={
            "email": "lock@test.local",
            "password": "Yanlis123",
        })
        assert response.status_code in (401, 429)

    locked = client.post("/login", json={
        "email": "lock@test.local",
        "password": "Secret123",
    })
    assert locked.status_code == 429

    with app.app_context():
        assert LoginAttempt.query.filter_by(email="lock@test.local").count() == 1


def test_event_rejection_requires_reason_and_capacity_cannot_drop_below_approved():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import Club, Event, EventApplication, User

        coordinator = User(
            full_name="Koordinatör",
            email="review@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="coordinator",
        )
        manager = User(
            full_name="Yönetici",
            email="capacity@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="club_manager",
        )
        student = User(
            full_name="Öğrenci",
            email="capacity-student@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="student",
        )
        db.session.add_all([coordinator, manager, student])
        db.session.flush()
        club = Club(name="Kontenjan Kulübü", description="Test", manager_id=manager.id)
        db.session.add(club)
        db.session.flush()
        event = Event(
            title="Kontenjan Testi",
            description="Açıklama",
            location="Salon",
            starts_at=datetime(2027, 1, 10, 10, 0, tzinfo=timezone.utc),
            capacity=2,
            status="approved",
            club_id=club.id,
        )
        db.session.add(event)
        db.session.flush()
        db.session.add(EventApplication(
            event_id=event.id,
            student_id=student.id,
            status="approved",
        ))
        db.session.commit()
        event_id = event.id

    client = app.test_client()
    client.post("/login", json={"email": "review@test.local", "password": "Secret123"})
    missing_reason = client.post(f"/api/events/{event_id}/review", json={"status": "rejected"})
    assert missing_reason.status_code == 400

    client.post("/logout", json={})
    client.post("/login", json={"email": "capacity@test.local", "password": "Secret123"})
    too_low = client.put(f"/api/events/{event_id}", json={"capacity": 0})
    assert too_low.status_code == 400


def test_cross_origin_mutation_is_rejected():
    app = make_app()
    client = app.test_client()

    response = client.post(
        "/register",
        json={
            "full_name": "Origin Test",
            "email": "origin@test.local",
            "password": "Secret123",
            "accepted_terms": True,
        },
        headers={"Origin": "https://evil.example"},
    )
    assert response.status_code == 403


def test_registration_rejects_invalid_field_types():
    app = make_app()
    client = app.test_client()

    response = client.post("/register", json={
        "full_name": ["Geçersiz"],
        "email": ["gecersiz@test.local"],
        "password": ["Secret123"],
        "accepted_terms": True,
    })
    assert response.status_code == 400


def test_event_requires_future_start_date():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import Club, User

        manager = User(
            full_name="Tarih Yöneticisi",
            email="date-manager@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="club_manager",
        )
        db.session.add(manager)
        db.session.flush()
        db.session.add(Club(name="Tarih Kulübü", description="Test", manager_id=manager.id))
        db.session.commit()

    client = app.test_client()
    client.post("/login", json={"email": "date-manager@test.local", "password": "Secret123"})

    past = client.post("/api/events", json={
        "title": "Geçmiş Etkinlik",
        "description": "Açıklama",
        "location": "Salon",
        "starts_at": "2020-01-10T10:00:00",
        "capacity": 20,
    })
    assert past.status_code == 400
    assert "sonraki" in " ".join(past.json["errors"])

    today = datetime.now(timezone.utc).replace(hour=10, minute=0, second=0, microsecond=0).isoformat()
    rejected_today = client.post("/api/events", json={
        "title": "Bugün",
        "description": "Açıklama",
        "location": "Salon",
        "starts_at": today,
        "capacity": 20,
    })
    assert rejected_today.status_code == 400


def test_separate_manager_login_profile_and_password():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import Club, User

        manager = User(
            full_name="Eski İsim",
            email="separate-manager@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="club_manager",
        )
        student = User(
            full_name="Öğrenci",
            email="separate-student@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="student",
        )
        db.session.add_all([manager, student])
        db.session.flush()
        db.session.add(Club(name="Ayırılmış Kulüp", description="Test", manager_id=manager.id))
        db.session.commit()

    client = app.test_client()

    wrong_portal = client.post("/login", json={
        "email": "separate-student@test.local",
        "password": "Secret123",
        "login_role": "club_manager",
    })
    assert wrong_portal.status_code == 403

    login = client.post("/login", json={
        "email": "separate-manager@test.local",
        "password": "Secret123",
        "login_role": "club_manager",
    })
    assert login.status_code == 200

    profile = client.get("/api/profile")
    assert profile.status_code == 200
    assert profile.json["user"]["role"] == "club_manager"

    update = client.put("/api/profile", json={"full_name": "Yeni İsim"})
    assert update.status_code == 200
    assert update.json["user"]["full_name"] == "Yeni İsim"

    wrong_password = client.put("/api/profile/password", json={
        "current_password": "Yanlis123",
        "new_password": "YeniSifre123",
    })
    assert wrong_password.status_code == 400

    changed = client.put("/api/profile/password", json={
        "current_password": "Secret123",
        "new_password": "YeniSifre123",
    })
    assert changed.status_code == 200

    club_page = client.get("/manager/club")
    assert club_page.status_code == 200
    assert "Ayırılmış Kulüp" in club_page.get_data(as_text=True)
