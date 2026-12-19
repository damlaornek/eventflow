# EventFlow

**University Event Management and Approval Platform**

EventFlow is a university-focused platform for discovering events and managing club event submissions, coordinator approvals, and student applications.

## MVP scope

- Role-based accounts: student, club manager, coordinator
- Club managers create events and submit them for approval
- Coordinators approve or reject submitted events
- Students browse approved events and apply
- QR attendance is intentionally outside the MVP scope

## Technology

- Python 3.11+
- Flask application factory
- Flask-SQLAlchemy and Flask-Migrate
- PostgreSQL for shared/deployed environments; SQLite for local quick start
- Server-rendered HTML, CSS, vanilla JavaScript

## Üye 3 - test ve teslim paketi

Yerel çalışma dalı: `fatih-feature/test-deploy`, kaynak `cagatay-backend@92394e2`.
Bu backend dalı tamamlanmış `damla-frontend` dalını içerir; `main` başlangıç sürümüdür.
Üye 3 teslim dalı: `fatih-feature/test-deploy`. PR incelemesi ve `main` birleştirmesi ekip tarafından yapılır. Canlı deployment henüz yapılmadı.

- [Sistem, ER diyagramı ve rol matrisi](docs/SISTEM.md)
- [API sözleşmesi ve Postman kullanımı](docs/API.md)
- [Postman koleksiyonu](docs/EventFlow.postman_collection.json)
- [Test raporu ve bilinen sınırlamalar](docs/TEST_RAPORU.md)
- [Deployment adımları](docs/DEPLOY.md)
- [Sunum, demo ve teslim kontrol listesi](docs/DEMO.md)

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q --junitxml=docs/test-results.xml
```

Testler kendi SQLite veritabanlarını kullanır; yerel demo veritabanını silmez.
Canlı adres: henüz oluşturulmadı. Sağlık endpoint'i: `/healthz`.

## Run locally

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env
python seed.py
python run.py
```

Open http://127.0.0.1:5000.

## Project structure

- `app/models.py`: initial user, club, event, and application data models
- `app/routes/`: Flask route blueprints
- `app/templates/`: HTML templates
- `app/static/`: CSS and JavaScript assets
- `tests/`: automated tests

## Collaboration

Create a feature branch for each task and open a Pull Request into `main`. Do not commit `.env`, credentials, or local database files.

## Development status

Authentication, role-based authorization, event CRUD, approval actions, applications, seed data, and dashboard summary endpoints are implemented.

Additional demo features include password reset, account deactivation/reactivation, support tickets, audit logs, club board management, club banner/amblem uploads, pagination, and public club/event views. QR attendance is not included.

### Database migrations

```bash
set FLASK_APP=run.py
python -m flask db upgrade
```

## Backend Kurulum ve Örnek Veri (Seed)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python seed.py
python run.py
```

### Hazır Demo Hesapları

Seed, bir koordinatör, bir kulüp yöneticisi ve iki öğrenci demo hesabı oluşturur.
Hesap adresleri `seed.py` içinde tanımlıdır. Parolaları yerel ortamda
`SEED_COORDINATOR_PASSWORD`, `SEED_MANAGER_PASSWORD` ve `SEED_STUDENT_PASSWORD`
değişkenleriyle belirleyin; gerçek parolaları GitHub'a veya paylaşılan belgelere yazmayın.

## Backend API Endpoint Listesi

### Kimlik Doğrulama (`auth`)

- `POST /register` — Yeni kayıt her zaman `student` rolünde açar
- `POST /login` — Giriş yapma ve oturum başlatma
- `POST /logout` — Oturumu kapatma
- `GET /api/me` — Giriş yapmış kullanıcının bilgilerini ve rolünü döndürür

### Etkinlikler (`events`)

- `GET /api/events` — Rol bazlı etkinlik listesi (öğrenciler sadece `approved` olanları görür)
- `GET /api/events/<id>` — Etkinlik detayı
- `POST /api/events` — Yeni etkinlik oluşturma (`club_manager`, `coordinator`)
- `PUT /api/events/<id>` — Etkinlik güncelleme
- `DELETE /api/events/<id>` — Etkinlik silme
- `POST /api/events/<id>/review` — Etkinliği onaylama veya reddetme (`coordinator`)

### Başvurular ve Özet (`applications`)

- `POST /api/events/<id>/apply` — Öğrencinin onaylı etkinliğe başvurması (mükerrer ve kontenjan kontrollü)
- `GET /api/my-applications` — Öğrencinin kendi başvuruları ve durumları
- `GET /api/events/<id>/applications` — Etkinliğe gelen başvuruları listeleme (`club_manager`, `coordinator`)
- `GET /api/clubs` — Kulüp listesini görüntüleme
- `POST /api/clubs/import` — Resmî kulüp listesini JSON `{ "clubs": [{ "name", "description" }] }` veya `text/csv` (`name,description` başlıklı UTF-8 CSV) biçiminde içe aktarma (`coordinator`)
- `PUT /api/clubs/<id>` — Kulüp adını/açıklamasını güncelleme; kulüp yöneticisi yalnızca kendi kulübünü düzenleyebilir
- `POST /api/clubs/<id>/manager` — Kulübe tek yöneticiyi atama (`coordinator`, `{ "user_id": <id> }`)
- `DELETE /api/clubs/<id>/manager` — Kulüp yöneticiliğini kaldırma (`coordinator`)
- `POST /api/applications/<id>/status` — Başvuruyu onaylama veya reddetme (`approved` / `rejected`)
- `GET /api/dashboard/summary` — Öğrenci, kulüp yöneticisi ve koordinatör için özet sayılar

### Güvenlik Uygulamaları

- Şifreler Werkzeug ile hashlenerek saklanır.
- HTML form işlemleri oturum tabanlı CSRF token ile korunur.
- Oturum cookie değerleri `HttpOnly` ve `SameSite=Lax` olarak ayarlanır.
- Giriş denemeleri aynı IP ve e-posta için 15 dakika içinde 5 denemeyle sınırlandırılır.
- Giriş denemeleri ve kilit süresi süreçler arası kalıcı olarak `login_attempts` tablosunda saklanır.
- Yeni kayıtlarda üniversite e-posta alanı ve kullanım koşulları sunucu tarafında doğrulanır.
- API mutasyonları JSON gövde, kaynak Host/Origin ve 2 MB istek boyutu sınırı ile korunur.
- Etkinlik kontenjanı, mükerrer başvuru ve kabul edilen başvuru sayıları veritabanı işlemlerinde kilitlenerek kontrol edilir.
- Üretim ortamında demo seed varsayılan olarak engellenir; açıkça `ALLOW_DEMO_SEED=true` ve seed parola değişkenleri ile çalıştırılabilir.
- Çıkış işlemi yalnızca `POST /logout` üzerinden yapılır.
- Kulüp yöneticileri yalnızca kendi kulüplerinin etkinlik ve başvurularına erişebilir.
