from flask import Blueprint, render_template

applications_bp = Blueprint("applications", __name__)


@applications_bp.get("/student/applications")
def student_applications():
    return render_template(
        "student/applications.html",
        navigation="student",
    )
