from flask import Blueprint, render_template, request, session
from app.extensions import db
from app.models import Club

from app.routes.auth import roles_required


dashboard_pages_bp = Blueprint("dashboard_pages", __name__)


@dashboard_pages_bp.get("/manager")
@roles_required("club_manager")
def manager_dashboard():
    return render_template("manager/dashboard.html", navigation="manager")


@dashboard_pages_bp.get("/manager/events")
@roles_required("club_manager")
def manager_events():
    return render_template("manager/events.html", navigation="manager")


@dashboard_pages_bp.get("/manager/events/new")
@roles_required("club_manager")
def manager_event_create():
    club = Club.query.filter_by(manager_id=session.get("user_id")).first()
    return render_template(
        "manager/event_form.html",
        navigation="manager",
        event_id=None,
        has_club=bool(club),
    )


@dashboard_pages_bp.get("/manager/events/<int:event_id>/edit")
@roles_required("club_manager")
def manager_event_edit(event_id):
    return render_template("manager/event_form.html", navigation="manager", event_id=event_id, has_club=True)


@dashboard_pages_bp.get("/manager/applications")
@roles_required("club_manager")
def manager_applications():
    return render_template("manager/applications.html", navigation="manager", event_id=None)


@dashboard_pages_bp.get("/manager/club")
@roles_required("club_manager")
def manager_club():
    user_id = session.get("user_id")
    club = Club.query.filter_by(manager_id=user_id).first()
    return render_template("manager/club.html", navigation="manager", club=club)


@dashboard_pages_bp.get("/manager/events/<int:event_id>/applications")
@roles_required("club_manager")
def manager_event_applications(event_id):
    return render_template("manager/applications.html", navigation="manager", event_id=event_id)


@dashboard_pages_bp.get("/coordinator")
@roles_required("coordinator")
def coordinator_dashboard():
    return render_template("coordinator/dashboard.html", navigation="coordinator")


@dashboard_pages_bp.get("/coordinator/events")
@roles_required("coordinator")
def coordinator_events():
    requested_status = request.args.get("status", "pending").strip()
    status_filter = "reviewed" if requested_status == "reviewed" else "pending"
    return render_template(
        "coordinator/events.html",
        navigation="coordinator",
        status_filter=status_filter,
    )


@dashboard_pages_bp.get("/coordinator/events/<int:event_id>")
@roles_required("coordinator")
def coordinator_event_detail(event_id):
    return render_template(
        "coordinator/event_detail.html",
        navigation="coordinator",
        event_id=event_id,
    )


@dashboard_pages_bp.get("/coordinator/clubs")
@roles_required("coordinator")
def coordinator_clubs():
    return render_template("coordinator/clubs.html", navigation="coordinator")


@dashboard_pages_bp.get("/coordinator/clubs/<int:club_id>")
@roles_required("coordinator")
def coordinator_club_detail(club_id):
    club = db.session.get(Club, club_id)
    if club is None:
        return render_template("clubs/not_found.html", navigation="coordinator"), 404
    return render_template(
        "coordinator/club_detail.html",
        navigation="coordinator",
        club=club,
    )


@dashboard_pages_bp.get("/coordinator/support")
@roles_required("coordinator")
def coordinator_support():
    return render_template("coordinator/support.html", navigation="coordinator")


@dashboard_pages_bp.get("/coordinator/users")
@roles_required("coordinator")
def coordinator_users():
    return render_template("coordinator/users.html", navigation="coordinator")


@dashboard_pages_bp.get("/coordinator/audit")
@roles_required("coordinator")
def coordinator_audit():
    return render_template("coordinator/audit.html", navigation="coordinator")
