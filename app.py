from flask import (
    Flask, request, jsonify, render_template,
    redirect, url_for, session
)
from functools import wraps
import os

app = Flask(__name__)

# Required by Flask to sign session cookies.
app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY",
    "classroom-demo-secret-change-me"
)

# Faculty credentials
faculty = {
    "marcel": "qwerty"
}

# Student credentials (username = student name in lowercase)
student_credentials = {
    "alice": "qwerty",
    "bob": "qwerty"
}

# In-memory database
students = [
    {"id": 101, "name": "Alice", "gpa": 3.8},
    {"id": 102, "name": "Bob", "gpa": 3.6}
]


# any logged in user (faculty or student)
def login_required(func):
    # prevents Flask from losing the function name
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "faculty" not in session and "student" not in session:
            return redirect(url_for("login"))

        return func(*args, **kwargs)

    return wrapper


# faculty only
def faculty_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        # student logged in -> blocked
        if "student" in session:
            return "Access denied", 403

        # not logged in -> go to login
        if "faculty" not in session:
            return redirect(url_for("login"))

        return func(*args, **kwargs)

    return wrapper


# check if the new student's id or username is already used
def is_duplicate(student_id, username):
    if username in student_credentials or username in faculty:
        return True

    for student in students:
        if student["id"] == student_id:
            return True

    return False


# add student to the list + create their login
def create_student(student_id, name, gpa):
    student = {
        "id": student_id,
        "name": name,
        "gpa": gpa
    }

    students.append(student)
    student_credentials[name.lower()] = "qwerty"

    return student


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        # faculty login
        if faculty.get(username) == password:
            session.clear()
            session["faculty"] = username

            return redirect(url_for("students_page"))

        # student login
        if student_credentials.get(username) == password:
            # find the student record that matches the username
            for student in students:
                if student["name"].lower() == username:
                    session.clear()
                    session["student"] = username
                    session["student_id"] = student["id"]

                    return redirect(url_for("students_page"))

        # wrong username or password
        return render_template(
            "login.html",
            error="Invalid username or password"
        ), 401

    # already logged in -> skip login page
    if "faculty" in session or "student" in session:
        return redirect(url_for("students_page"))

    return render_template("login.html")


@app.post("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.get("/")
@login_required
def index():
    return redirect(url_for("students_page"))


@app.get("/students/view")
@login_required
def students_page():
    # faculty -> see all students
    if "faculty" in session:
        return render_template(
            "students.html",
            students=students
        )

    # student -> see only their own record
    my_record = []
    for student in students:
        if student["id"] == session["student_id"]:
            my_record.append(student)

    return render_template(
        "students.html",
        students=my_record
    )


@app.post("/students")
@faculty_required
def add_student():
    new_student = request.get_json(silent=True)

    student_id = int(new_student["id"])
    name = str(new_student["name"]).strip()
    gpa = float(new_student["gpa"])

    # name/id must be unique
    if is_duplicate(student_id, name.lower()):
        return jsonify({"error": "Student ID or name already exists"}), 400

    student = create_student(student_id, name, gpa)
    return jsonify(student), 201


@app.get("/students/<int:id>/edit")
@faculty_required
def edit_student_page(id):
    for student in students:
        if student["id"] == id:
            return render_template(
                "edit_student.html",
                student=student
            )

    return "Student not found", 404


@app.put("/students/<int:id>")
@faculty_required
def update_student(id):
    updated_data = request.get_json()

    for student in students:
        if student["id"] == id:
            changes = {}
            name = str(updated_data["name"]).strip()
            changes["name"] = name
            gpa = float(updated_data["gpa"])
            changes["gpa"] = gpa

            student.update(changes)
            return jsonify(student)

    return jsonify({"error": "Student not found"}), 404


@app.delete("/students/<int:id>")
@faculty_required
def delete_student(id):
    for student in students:
        if student["id"] == id:
            students.remove(student)
            # remove their login too
            student_credentials.pop(student["name"].lower(), None)
            return jsonify({"message": "Student deleted"})

    return jsonify({"error": "Student not found"}), 404


@app.route("/students/add", methods=["GET", "POST"])
@faculty_required
def add_student_page():
    if request.method == "POST":
        student_id = request.form.get("id", type=int)
        name = request.form.get("name", "").strip()
        gpa = request.form.get("gpa", type=float)

        # name/id must be unique
        if is_duplicate(student_id, name.lower()):
            return "Student ID or name already exists", 400

        create_student(student_id, name, gpa)
        return redirect(url_for("students_page"))

    return render_template("add_student.html")