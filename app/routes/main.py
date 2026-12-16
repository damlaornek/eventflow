from flask import Blueprint, render_template

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def index():
    return render_template("index.html")


@main_bp.get("/login")
def login():
    return render_template("auth/login.html", login_role="student")


@main_bp.get("/manager/login")
def manager_login():
    return render_template("auth/login.html", login_role="club_manager")


@main_bp.get("/coordinator/login")
def coordinator_login():
    return render_template("auth/login.html", login_role="coordinator")


@main_bp.get("/register")
def register():
    return render_template("auth/register.html")
