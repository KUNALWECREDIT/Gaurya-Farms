"""
Gaurya Farm Dashboard
======================
A small Flask app that:
  1. Protects everything behind a login screen.
  2. Lets a logged-in user upload the farm's Excel workbook.
  3. Parses it (parser.py) and caches the result as JSON on disk, so the
     dashboard survives restarts without needing the spreadsheet re-uploaded.
  4. Serves a single-page dashboard (templates/index.html) that reads the
     cached JSON through /api/data and renders it with Chart.js.

Run locally:
    pip install -r requirements.txt
    export FARM_USERNAME=admin
    export FARM_PASSWORD=change-me
    export FLASK_SECRET_KEY=$(python3 -c "import secrets;print(secrets.token_hex(32))")
    python3 app.py

Then open http://localhost:5000
"""
import os
import json
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request, redirect, url_for,
    session, jsonify, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from parser import parse_workbook

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
CACHE_DIR = os.path.join(BASE_DIR, "cache")
CACHE_FILE = os.path.join(CACHE_DIR, "data.json")
ALLOWED_EXTENSIONS = {"xlsx", "xlsm"}

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(CACHE_DIR, exist_ok=True)

app = Flask(__name__, template_folder=".", static_folder="static")
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25 MB upload cap
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-only-change-this-secret")

# --- credentials -----------------------------------------------------
# Set FARM_USERNAME / FARM_PASSWORD env vars in production. These
# defaults exist only so the app runs out of the box for a first look.
FARM_USERNAME = os.environ.get("FARM_USERNAME", "admin")
FARM_PASSWORD_HASH = os.environ.get("FARM_PASSWORD_HASH") or generate_password_hash(
    os.environ.get("FARM_PASSWORD", "gaurya2026")
)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def load_cache():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r") as f:
                return json.load(f)
        except (json.JSONDecodeError, OSError):
            return None
    return None


# --- routes ------------------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        valid = username == FARM_USERNAME and check_password_hash(FARM_PASSWORD_HASH, password)
        if valid:
            session["logged_in"] = True
            session["username"] = username
            nxt = request.args.get("next") or url_for("dashboard")
            return redirect(nxt)
        flash("Incorrect username or password.")
        return redirect(url_for("login"))
    if session.get("logged_in"):
        return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard():
    has_data = load_cache() is not None
    return render_template("index.html", has_data=has_data, username=session.get("username"))


@app.route("/upload", methods=["POST"])
@login_required
def upload():
    file = request.files.get("workbook")
    if not file or file.filename == "":
        flash("Choose an .xlsx file first.")
        return redirect(url_for("dashboard"))
    if not allowed_file(file.filename):
        flash("Only .xlsx / .xlsm files are supported.")
        return redirect(url_for("dashboard"))

    filename = secure_filename(file.filename)
    stamped_name = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{filename}"
    save_path = os.path.join(UPLOAD_DIR, stamped_name)
    file.save(save_path)

    try:
        data = parse_workbook(save_path)
        data["meta"] = {
            "source_file": filename,
            "uploaded_at": datetime.now().isoformat(),
            "uploaded_by": session.get("username"),
        }
        with open(CACHE_FILE, "w") as f:
            json.dump(data, f, indent=2, default=str)
        flash(f"Uploaded and processed '{filename}' successfully.")
    except Exception as e:
        flash(f"Could not process that file: {e}")

    return redirect(url_for("dashboard"))


@app.route("/api/data")
@login_required
def api_data():
    data = load_cache()
    if data is None:
        return jsonify({"empty": True})
    return jsonify(data)


@app.route("/healthz")
def healthz():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    app.run(host="0.0.0.0", port=port, debug=debug)
