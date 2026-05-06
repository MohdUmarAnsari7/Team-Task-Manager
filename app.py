from flask import Flask, request, jsonify
from models import db, User, Project, ProjectMember, Task
from config import Config
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import (
    JWTManager, create_access_token, jwt_required, get_jwt_identity
)
from datetime import datetime

app = Flask(__name__)
app.config.from_object(Config)

db.init_app(app)
jwt = JWTManager(app)

# ---------- INIT DB ----------
@app.before_first_request
def create_tables():
    db.create_all()

# ---------- AUTH ----------
@app.route("/signup", methods=["POST"])
def signup():
    data = request.json

    hashed_password = generate_password_hash(data["password"])

    user = User(
        name=data["name"],
        email=data["email"],
        password=hashed_password,
        role=data.get("role", "member")
    )

    db.session.add(user)
    db.session.commit()

    return jsonify({"msg": "User created"})


@app.route("/login", methods=["POST"])
def login():
    data = request.json
    user = User.query.filter_by(email=data["email"]).first()

    if user and check_password_hash(user.password, data["password"]):
        token = create_access_token(identity={"id": user.id, "role": user.role})
        return jsonify({"token": token})

    return jsonify({"msg": "Invalid credentials"}), 401


# ---------- PROJECT ----------
@app.route("/projects", methods=["POST"])
@jwt_required()
def create_project():
    current = get_jwt_identity()

    if current["role"] != "admin":
        return jsonify({"msg": "Only admin allowed"}), 403

    data = request.json

    project = Project(name=data["name"], created_by=current["id"])
    db.session.add(project)
    db.session.commit()

    return jsonify({"msg": "Project created"})


@app.route("/projects", methods=["GET"])
@jwt_required()
def get_projects():
    current = get_jwt_identity()

    projects = Project.query.filter_by(created_by=current["id"]).all()

    return jsonify([{"id": p.id, "name": p.name} for p in projects])


# ---------- TASK ----------
@app.route("/tasks", methods=["POST"])
@jwt_required()
def create_task():
    data = request.json

    task = Task(
        title=data["title"],
        description=data.get("description"),
        project_id=data["project_id"],
        assigned_to=data["assigned_to"],
        status="todo",
        due_date=datetime.strptime(data["due_date"], "%Y-%m-%d")
    )

    db.session.add(task)
    db.session.commit()

    return jsonify({"msg": "Task created"})


@app.route("/tasks", methods=["GET"])
@jwt_required()
def get_tasks():
    current = get_jwt_identity()

    tasks = Task.query.filter_by(assigned_to=current["id"]).all()

    return jsonify([
        {
            "id": t.id,
            "title": t.title,
            "status": t.status
        } for t in tasks
    ])


@app.route("/tasks/<int:id>/status", methods=["PUT"])
@jwt_required()
def update_status(id):
    data = request.json
    task = Task.query.get(id)

    task.status = data["status"]
    db.session.commit()

    return jsonify({"msg": "Updated"})


# ---------- RUN ----------
if __name__ == "__main__":
    app.run(debug=True)