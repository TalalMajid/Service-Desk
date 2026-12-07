import secrets
import socket
from datetime import datetime, timezone

import psycopg2
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for

import db
from config import Config

app = Flask(__name__)
app.config["SECRET_KEY"] = Config.SECRET_KEY

STATUSES = ["Pending", "In Progress", "Completed"]
CATEGORIES = ["IT Support", "Maintenance", "Event Assistance", "Facilities", "Other"]
PRIORITIES = ["Low", "Medium", "High", "Urgent"]
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
FORM_FIELDS = ("title", "description", "requester_name", "requester_email", "category", "priority")


# ---------- helpers ----------
def make_code():
    return "SR-" + "".join(secrets.choice(CODE_ALPHABET) for _ in range(5))


def validate(f):
    errors = {}
    if not 3 <= len(f["title"]) <= 120:
        errors["title"] = "Title must be 3 to 120 characters."
    if not 10 <= len(f["description"]) <= 2000:
        errors["description"] = "Please describe the issue in 10 to 2000 characters."
    if not f["requester_name"] or len(f["requester_name"]) > 80:
        errors["requester_name"] = "Your name is required (max 80 characters)."
    email = f["requester_email"]
    if "@" not in email or "." not in email.split("@")[-1] or len(email) > 120:
        errors["requester_email"] = "Enter a valid email address."
    if f["category"] not in CATEGORIES:
        errors["category"] = "Choose a category."
    if f["priority"] not in PRIORITIES:
        errors["priority"] = "Choose a priority."
    return errors


def create_request(f):
    with db.cursor() as cur:
        while True:
            code = make_code()
            cur.execute("SELECT 1 FROM requests WHERE code = %s", (code,))
            if not cur.fetchone():
                break
        cur.execute(
            """INSERT INTO requests
               (code, title, description, requester_name, requester_email, category, priority)
               VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id""",
            (code, f["title"], f["description"], f["requester_name"],
             f["requester_email"], f["category"], f["priority"]),
        )
        rid = cur.fetchone()["id"]
        cur.execute(
            "INSERT INTO request_events (request_id, status, note) VALUES (%s, 'Pending', %s)",
            (rid, "Request submitted"),
        )
    return code


def set_status(code, status, note=""):
    with db.cursor() as cur:
        cur.execute(
            "UPDATE requests SET status = %s, updated_at = NOW() WHERE code = %s RETURNING id",
            (status, code),
        )
        row = cur.fetchone()
        if not row:
            return False
        cur.execute(
            "INSERT INTO request_events (request_id, status, note) VALUES (%s, %s, %s)",
            (row["id"], status, note or f"Status changed to {status}"),
        )
    return True


def serialize(row):
    out = dict(row)
    for key in ("created_at", "updated_at"):
        if out.get(key):
            out[key] = out[key].isoformat()
    return out


# ---------- template helpers ----------
@app.context_processor
def inject_globals():
    return dict(
        org_name=Config.ORG_NAME,
        hostname=socket.gethostname(),
        env=Config.APP_ENV,
        STATUSES=STATUSES,
        CATEGORIES=CATEGORIES,
        PRIORITIES=PRIORITIES,
    )


@app.template_filter("ago")
def ago(dt):
    if not dt:
        return ""
    seconds = int((datetime.now(timezone.utc) - dt).total_seconds())
    if seconds < 60:
        return "just now"
    if seconds < 3600:
        return f"{seconds // 60} min ago"
    if seconds < 86400:
        return f"{seconds // 3600} h ago"
    return f"{seconds // 86400} d ago"


@app.before_request
def prepare_database():
    if request.endpoint in (None, "static", "health"):
        return
    db.ensure_schema()


@app.errorhandler(psycopg2.OperationalError)
def database_offline(err):
    if request.path.startswith("/api"):
        return jsonify(error="database unavailable"), 503
    return render_template("offline.html", db_host=Config.DB_HOST, db_port=Config.DB_PORT), 503


# ---------- pages ----------
@app.route("/")
def board():
    with db.cursor() as cur:
        cur.execute(
            """SELECT * FROM requests
               ORDER BY CASE priority WHEN 'Urgent' THEN 0 WHEN 'High' THEN 1
                                      WHEN 'Medium' THEN 2 ELSE 3 END,
                        created_at DESC"""
        )
        rows = cur.fetchall()
    columns = {s: [r for r in rows if r["status"] == s] for s in STATUSES}
    stats = {
        "total": len(rows),
        "open": len(columns["Pending"]) + len(columns["In Progress"]),
        "urgent": sum(1 for r in rows if r["priority"] == "Urgent" and r["status"] != "Completed"),
        "done": len(columns["Completed"]),
    }
    return render_template("board.html", columns=columns, stats=stats)


@app.route("/new", methods=["GET", "POST"])
def new_request():
    if request.method == "POST":
        form = {k: request.form.get(k, "").strip() for k in FORM_FIELDS}
        errors = validate(form)
        if errors:
            return render_template("new.html", form=form, errors=errors), 400
        code = create_request(form)
        flash(f"Request submitted. Your tracking code is {code}. Keep it safe!", "success")
        return redirect(url_for("track_detail", code=code))
    return render_template("new.html", form={"category": CATEGORIES[0], "priority": "Medium"}, errors={})


@app.route("/track")
def track():
    code = request.args.get("code", "").strip().upper()
    if code:
        return redirect(url_for("track_detail", code=code))
    return render_template("track.html", req=None, events=[], code="", not_found=False)


@app.route("/track/<code>")
def track_detail(code):
    code = code.upper()
    events = []
    with db.cursor() as cur:
        cur.execute("SELECT * FROM requests WHERE code = %s", (code,))
        req = cur.fetchone()
        if req:
            cur.execute(
                "SELECT * FROM request_events WHERE request_id = %s ORDER BY created_at DESC, id DESC",
                (req["id"],),
            )
            events = cur.fetchall()
    status_code = 200 if req else 404
    return render_template("track.html", req=req, events=events, code=code, not_found=req is None), status_code


@app.post("/requests/<code>/status")
def update_status(code):
    code = code.upper()
    status = request.form.get("status", "")
    if status not in STATUSES:
        flash("Unknown status.", "error")
    elif set_status(code, status):
        flash(f"{code} moved to {status}.", "success")
    else:
        flash("Request not found.", "error")
    return redirect(url_for("board"))


# ---------- JSON API ----------
@app.get("/health")
def health():
    up = db.is_available()
    return jsonify(
        status="ok",
        database="up" if up else "down",
        environment=Config.APP_ENV,
        served_by=socket.gethostname(),
    )


@app.get("/api/requests")
def api_list():
    status = request.args.get("status")
    with db.cursor() as cur:
        if status:
            cur.execute("SELECT * FROM requests WHERE status = %s ORDER BY created_at DESC", (status,))
        else:
            cur.execute("SELECT * FROM requests ORDER BY created_at DESC")
        rows = cur.fetchall()
    return jsonify(count=len(rows), requests=[serialize(r) for r in rows])


@app.get("/api/requests/<code>")
def api_get(code):
    with db.cursor() as cur:
        cur.execute("SELECT * FROM requests WHERE code = %s", (code.upper(),))
        row = cur.fetchone()
    if not row:
        return jsonify(error="not found"), 404
    return jsonify(serialize(row))


@app.post("/api/requests")
def api_create():
    data = request.get_json(silent=True) or {}
    form = {k: str(data.get(k, "")).strip() for k in FORM_FIELDS}
    form["category"] = form["category"] or CATEGORIES[0]
    form["priority"] = form["priority"] or "Medium"
    errors = validate(form)
    if errors:
        return jsonify(errors=errors), 400
    code = create_request(form)
    return jsonify(code=code, status="Pending"), 201


@app.patch("/api/requests/<code>/status")
def api_status(code):
    data = request.get_json(silent=True) or {}
    status = data.get("status", "")
    if status not in STATUSES:
        return jsonify(error="invalid status", allowed=STATUSES), 400
    if not set_status(code.upper(), status, str(data.get("note", "")).strip()):
        return jsonify(error="not found"), 404
    return jsonify(code=code.upper(), status=status)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=Config.APP_PORT, debug=(Config.APP_ENV == "development"))