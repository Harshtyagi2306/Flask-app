import os

import psycopg
from flask import Flask, jsonify, request
from psycopg.rows import dict_row

app = Flask(__name__)


def database_config():
    return {
        "host": os.environ.get("DB_HOST", "db"),
        "port": int(os.environ.get("DB_PORT", "5432")),
        "dbname": os.environ["DB_NAME"],
        "user": os.environ["DB_USER"],
        "password": os.environ["DB_PASSWORD"],
        "connect_timeout": 3,
    }


def get_connection():
    return psycopg.connect(**database_config(), row_factory=dict_row)


@app.get("/api/health")
def health():
    try:
        with get_connection() as connection:
            connection.execute("SELECT 1").fetchone()
        return jsonify(status="ok", database="reachable")
    except Exception:
        app.logger.exception("Database health check failed")
        return jsonify(status="error", database="unreachable"), 503


@app.get("/api/tasks")
def list_tasks():
    with get_connection() as connection:
        tasks = connection.execute(
            "SELECT id, title, completed, created_at FROM tasks ORDER BY id"
        ).fetchall()
    return jsonify(tasks)


@app.post("/api/tasks")
def create_task():
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("title"), str):
        return jsonify(error="A JSON string field named 'title' is required."), 400
    title = data["title"].strip()
    if not title:
        return jsonify(error="Task title cannot be empty."), 400
    if len(title) > 200:
        return jsonify(error="Task title must be 200 characters or fewer."), 400
    with get_connection() as connection:
        task = connection.execute(
            "INSERT INTO tasks (title) VALUES (%s) "
            "RETURNING id, title, completed, created_at",
            (title,),
        ).fetchone()
    return jsonify(task), 201


@app.patch("/api/tasks/<int:task_id>")
def update_task(task_id):
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or not isinstance(data.get("completed"), bool):
        return jsonify(error="A JSON boolean field named 'completed' is required."), 400
    with get_connection() as connection:
        task = connection.execute(
            "UPDATE tasks SET completed = %s WHERE id = %s "
            "RETURNING id, title, completed, created_at",
            (data["completed"], task_id),
        ).fetchone()
    if task is None:
        return jsonify(error="Task not found."), 404
    return jsonify(task)


@app.errorhandler(psycopg.Error)
def database_error(error):
    app.logger.exception("Database operation failed", exc_info=error)
    return jsonify(error="The database request failed. Try again shortly."), 503

