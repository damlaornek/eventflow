from flask import Blueprint, render_template

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
def index():
    return render_template("index.html")


@main_bp.get("/login")
def login():
    return render_template("auth.html", mode="login")


@main_bp.get("/register")
def register():
    return render_template("auth.html", mode="register")
