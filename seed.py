import os
from datetime import datetime, timedelta, timezone

from werkzeug.security import generate_password_hash

from app import create_app
from app.extensions import db
from app.models import Club, Event, User


app = create_app()

with app.app_context():
    environment = os.getenv("ENVIRONMENT", "development").strip().lower()
    if environment == "production" and os.getenv("ALLOW_DEMO_SEED", "").lower() != "true":
        raise RuntimeError(
            "Üretim ortamında demo seed çalıştırılamaz. "
            "Bunu bilerek yapmak için ALLOW_DEMO_SEED=true ayarlayın."
        )
    if environment == "production":
        required_passwords = (
            "SEED_COORDINATOR_PASSWORD",
            "SEED_MANAGER_PASSWORD",
            "SEED_STUDENT_PASSWORD",
        )
        missing = [name for name in required_passwords if not os.getenv(name)]
        if missing:
            raise RuntimeError(
                "Üretim demo seed için eksik ortam değişkenleri: " + ", ".join(missing)
            )

    db.create_all()

    accounts = {
        "admin@uni.edu.tr": ("Sistem Koordinatörü", os.getenv("SEED_COORDINATOR_PASSWORD", "Admin1234!"), "coordinator"),
        "kulup@uni.edu.tr": ("Teknoloji Kulübü Yöneticisi", os.getenv("SEED_MANAGER_PASSWORD", "Kulup1234!"), "club_manager"),
        "ogrenci1@uni.edu.tr": ("Ayşe Öğrenci", os.getenv("SEED_STUDENT_PASSWORD", "Ogrenci123!"), "student"),
        "ogrenci2@uni.edu.tr": ("Mehmet Öğrenci", os.getenv("SEED_STUDENT_PASSWORD", "Ogrenci123!"), "student"),
    }

    users = {}
    for email, (full_name, password, role) in accounts.items():
        user = User.query.filter_by(email=email).first()
        if not user:
            user = User(full_name=full_name, email=email, password_hash=generate_password_hash(password), role=role)
            db.session.add(user)
            db.session.flush()
        else:
            user.full_name = full_name
            user.password_hash = generate_password_hash(password)
            user.role = role
            user.is_active = True
        users[email] = user

    club = Club.query.filter_by(name="Teknoloji Kulübü").first()
    if not club:
        club = Club(
            name="Teknoloji Kulübü",
            description="Teknoloji, yazılım ve inovasyon etkinlikleri",
            manager_id=users["kulup@uni.edu.tr"].id,
        )
        db.session.add(club)
        db.session.flush()
    else:
        club.description = "Teknoloji, yazılım ve inovasyon etkinlikleri"
        club.manager_id = users["kulup@uni.edu.tr"].id

    if Event.query.count() == 0:
        db.session.add_all([
            Event(
                title="Teknoloji Zirvesi",
                description="Öğrenciler için teknoloji konuşmaları ve demo alanı.",
                location="Kongre Merkezi",
                starts_at=datetime.now(timezone.utc) + timedelta(days=7),
                capacity=120,
                status="approved",
                club_id=club.id,
            ),
            Event(
                title="Yapay Zeka Atölyesi",
                description="Temel yapay zeka araçlarıyla uygulamalı atölye.",
                location="Bilgisayar Lab. 2",
                starts_at=datetime.now(timezone.utc) + timedelta(days=12),
                capacity=40,
                status="pending",
                club_id=club.id,
            ),
        ])

    db.session.commit()
    print("Seed tamamlandı: 4 kullanıcı, 1 kulüp, 2 etkinlik.")
