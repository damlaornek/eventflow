from datetime import datetime, timezone
from io import BytesIO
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


def test_each_database_club_has_public_profile_and_private_board():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import Club

        club = Club(
            name="Ayrı Profil Kulübü",
            description="Kulübün açık profili",
            president_name="Açık Başkan",
            vice_president_name="Açık Başkan Yardımcısı",
            board_members=["Gizli Üye 1", "Gizli Üye 2"],
        )
        db.session.add(club)
        db.session.commit()
        club_id = club.id

    client = app.test_client()
    listing = client.get("/clubs")
    assert listing.status_code == 200
    assert f'href="/clubs/{club_id}"' in listing.get_data(as_text=True)

    profile = client.get(f"/clubs/{club_id}")
    assert profile.status_code == 200
    html = profile.get_data(as_text=True)
    assert "Açık Başkan" in html
    assert "Açık Başkan Yardımcısı" in html
    assert "Gizli Üye 1" not in html
    assert "Gizli Üye 2" not in html

    public_api = client.get("/api/clubs")
    assert public_api.status_code == 200
    public_club = next(
        item for item in public_api.json["clubs"]
        if item["id"] == club_id
    )
    assert public_club["president_name"] == "Açık Başkan"
    assert public_club["vice_president_name"] == "Açık Başkan Yardımcısı"
    assert "board_members" not in public_club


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


def test_separate_manager_login_and_club_page():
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

    club_page = client.get("/manager/club")
    assert club_page.status_code == 200
    assert "Ayırılmış Kulüp" in club_page.get_data(as_text=True)


def test_club_logo_banner_upload_and_support_ticket():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import Club, User

        manager = User(
            full_name="Görsel Yöneticisi",
            email="club-images@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="club_manager",
        )
        db.session.add(manager)
        db.session.flush()
        club = Club(name="Görsel Kulübü", description="Test", manager_id=manager.id)
        db.session.add(club)
        db.session.commit()
        club_id = club.id

    client = app.test_client()
    client.post("/login", json={
        "email": "club-images@test.local",
        "password": "Secret123",
    })

    png = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
    upload = client.post(
        f"/api/clubs/{club_id}/images",
        data={
            "logo": (BytesIO(png), "logo.png", "image/png"),
            "banner": (BytesIO(png), "banner.png", "image/png"),
        },
        content_type="multipart/form-data",
    )
    assert upload.status_code == 200
    assert upload.json["logo_url"].startswith("/club-images/")
    assert upload.json["banner_url"].startswith("/club-images/")

    public_profile = client.get(f"/clubs/{club_id}")
    assert public_profile.status_code == 200
    html = public_profile.get_data(as_text=True)
    assert "/club-images/" in html

    ticket = client.post("/api/support", json={
        "name": "Görsel Yöneticisi",
        "email": "club-images@test.local",
        "subject": "Giriş sorunu",
        "message": "Destek talebi test mesajı.",
    })
    assert ticket.status_code == 201
    assert ticket.json["ticket_id"] > 0


def test_coordinator_club_board_and_event_delete():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import Club, Event, User

        coordinator = User(
            full_name="Koordinatör",
            email="board-coordinator@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="coordinator",
        )
        manager = User(
            full_name="Kulüp Yöneticisi",
            email="board-manager@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="club_manager",
        )
        db.session.add_all([coordinator, manager])
        db.session.flush()
        club = Club(
            name="Yönetim Kurulu Kulübü",
            description="Test",
            manager_id=manager.id,
        )
        db.session.add(club)
        db.session.flush()
        event = Event(
            title="Silinecek Etkinlik",
            description="Açıklama",
            location="Salon",
            starts_at=datetime(2027, 1, 10, 10, 0, tzinfo=timezone.utc),
            capacity=20,
            status="approved",
            club_id=club.id,
        )
        db.session.add(event)
        db.session.commit()
        club_id = club.id
        event_id = event.id

    client = app.test_client()
    client.post("/login", json={
        "email": "board-coordinator@test.local",
        "password": "Secret123",
    })

    board = client.put(f"/api/clubs/{club_id}", json={
        "president_name": "Başkan",
        "vice_president_name": "Başkan Yardımcısı",
        "board_members": ["Üye Bir", "Üye İki"],
    })
    assert board.status_code == 200
    assert board.json["club"]["vice_president_name"] == "Başkan Yardımcısı"
    assert board.json["club"]["board_members"] == ["Üye Bir", "Üye İki"]

    coordinator_api = client.get("/api/clubs")
    assert coordinator_api.status_code == 200
    coordinator_club = next(
        item for item in coordinator_api.json["clubs"]
        if item["id"] == club_id
    )
    assert coordinator_club["board_members"] == ["Üye Bir", "Üye İki"]

    club_detail = client.get(f"/coordinator/clubs/{club_id}")
    assert club_detail.status_code == 200
    html = club_detail.get_data(as_text=True)
    assert "Yönetim Kurulu" in html
    assert "Başkan Yardımcısı" in html

    deleted = client.delete(f"/api/events/{event_id}")
    assert deleted.status_code == 200


def test_manager_and_coordinator_can_open_public_event_and_club_pages():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import User

        db.session.add_all([
            User(
                full_name="Külüp Yöneticisi",
                email="public-manager@test.local",
                password_hash=generate_password_hash("Secret123"),
                role="club_manager",
            ),
            User(
                full_name="Koordinatör",
                email="public-coordinator@test.local",
                password_hash=generate_password_hash("Secret123"),
                role="coordinator",
            ),
        ])
        db.session.commit()

    client = app.test_client()

    client.post("/login", json={
        "email": "public-manager@test.local",
        "password": "Secret123",
        "login_role": "club_manager",
    })
    manager_panel = client.get("/manager")
    assert manager_panel.status_code == 200
    manager_html = manager_panel.get_data(as_text=True)
    assert 'href="/events"' in manager_html
    assert 'href="/clubs"' in manager_html
    assert client.get("/events").status_code == 200
    assert client.get("/clubs").status_code == 200

    client.post("/logout", json={})
    client.post("/login", json={
        "email": "public-coordinator@test.local",
        "password": "Secret123",
        "login_role": "coordinator",
    })
    coordinator_panel = client.get("/coordinator")
    assert coordinator_panel.status_code == 200
    coordinator_html = coordinator_panel.get_data(as_text=True)
    assert 'href="/events"' in coordinator_html
    assert 'href="/clubs"' in coordinator_html


def test_support_tickets_and_club_leadership_bubbles():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import Club, User

        coordinator = User(
            full_name="Destek Koordinatörü",
            email="support-coordinator@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="coordinator",
        )
        db.session.add(coordinator)
        db.session.flush()
        db.session.add(Club(
            name="Balon Kulüp",
            description="Test",
            president_name="Başkan Adı",
            vice_president_name="Başkan Yardımcısı Adı",
            board_members=["Üye Bir", "Üye İki"],
        ))
        db.session.commit()
        club_id = Club.query.filter_by(name="Balon Kulüp").first().id

    client = app.test_client()
    ticket = client.post("/api/support", json={
        "name": "Destek Kullanıcısı",
        "email": "support-user@test.local",
        "subject": "Kulüp bilgisi",
        "message": "Kulüp sayfasıyla ilgili bir yardım talebi.",
    })
    assert ticket.status_code == 201
    ticket_id = ticket.json["ticket_id"]

    client.post("/login", json={
        "email": "support-coordinator@test.local",
        "password": "Secret123",
        "login_role": "coordinator",
    })
    tickets = client.get("/api/support/tickets")
    assert tickets.status_code == 200
    assert any(item["id"] == ticket_id for item in tickets.json["tickets"])

    closed = client.put(f"/api/support/tickets/{ticket_id}", json={"status": "closed"})
    assert closed.status_code == 200

    support_page = client.get("/coordinator/support")
    assert support_page.status_code == 200
    assert 'Destek Talepleri' in support_page.get_data(as_text=True)

    club_detail = client.get(f"/coordinator/clubs/{club_id}")
    assert club_detail.status_code == 200
    html = club_detail.get_data(as_text=True)
    assert "Başkan Yardımcısı" in html
    assert "Üye Bir" in html
    assert "Üye İki" in html


def test_password_reset_request_confirm_and_reuse():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import PasswordResetToken, User

        db.session.add(User(
            full_name="Şifre Kullanıcısı",
            email="reset@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="student",
        ))
        db.session.commit()

    client = app.test_client()
    requested = client.post("/api/password-reset/request", json={"email": "reset@test.local"})
    assert requested.status_code == 200
    reset_url = requested.json["reset_url"]
    assert "/password-reset/" in reset_url
    token = reset_url.rsplit("/", 1)[1]

    confirmed = client.post("/api/password-reset/confirm", json={
        "token": token,
        "password": "YeniSecret123",
    })
    assert confirmed.status_code == 200

    reused = client.post("/api/password-reset/confirm", json={
        "token": token,
        "password": "BaskaSecret123",
    })
    assert reused.status_code == 400

    login = client.post("/login", json={
        "email": "reset@test.local",
        "password": "YeniSecret123",
    })
    assert login.status_code == 200

    with app.app_context():
        assert PasswordResetToken.query.count() == 1


def test_coordinator_can_deactivate_reactivate_and_audit():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import User

        coordinator = User(
            full_name="Denetim Koordinatörü",
            email="audit-coordinator@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="coordinator",
        )
        student = User(
            full_name="Durum Öğrencisi",
            email="status-student@test.local",
            password_hash=generate_password_hash("Secret123"),
            role="student",
        )
        db.session.add_all([coordinator, student])
        db.session.commit()
        student_id = student.id

    client = app.test_client()
    client.post("/login", json={
        "email": "audit-coordinator@test.local",
        "password": "Secret123",
        "login_role": "coordinator",
    })

    deactivated = client.put(f"/api/users/{student_id}/status", json={"is_active": False})
    assert deactivated.status_code == 200
    reactivated = client.put(f"/api/users/{student_id}/status", json={"is_active": True})
    assert reactivated.status_code == 200

    audit = client.get("/api/audit")
    assert audit.status_code == 200
    assert any(item["action"] == "update_user_status" for item in audit.json["logs"])

    users = client.get("/api/users?include_inactive=true")
    assert users.status_code == 200
    assert any(user["id"] == student_id and user["is_active"] for user in users.json["users"])


def test_event_and_club_pagination():
    app = make_app()
    with app.app_context():
        from app.extensions import db
        from app.models import Club

        db.session.add_all([
            Club(name="Sayfalama Kulüp 1", description="Test"),
            Club(name="Sayfalama Kulüp 2", description="Test"),
        ])
        db.session.commit()

    client = app.test_client()
    clubs = client.get("/api/clubs?page=1&per_page=1")
    assert clubs.status_code == 200
    assert len(clubs.json["clubs"]) == 1
    assert clubs.json["pagination"]["total"] == 2
    assert clubs.json["pagination"]["pages"] == 2

    events = client.get("/api/events?page=1&per_page=10")
    assert events.status_code == 200
    assert "pagination" in events.json
