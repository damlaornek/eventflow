# EventFlow

**University Event Management and Approval Platform**

EventFlow is a university-focused platform for discovering events and managing club event submissions, coordinator approvals, and student applications.

## MVP scope

- Role-based accounts: student, club manager, coordinator/admin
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

## Run locally

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
copy .env.example .env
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

Initial runnable landing page and domain model scaffold. Authentication, event CRUD, approval actions, applications, role-based authorization, and deployment are the next implementation milestones.
