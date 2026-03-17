import os
from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    render_template,
    request,
    abort,
    send_from_directory,
    url_for,
    redirect,
)
from flask_login import login_required

from app.models.user import User

admin_bp = Blueprint(
    "admin", __name__, template_folder="../templates/admin", static_folder="../static/admin"
)


@admin_bp.route("/")
@admin_bp.route("/dashboard")
@login_required
def dashboard():
    # Compte des utilisateurs
    users_count = User.query.count()

    # Compte des images du viewer NASA
    img_dir = Path("app/static/nasa_image_viewer/images")
    images_count = 0
    if img_dir.exists():
        images_count = len(
            [p for p in img_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".gif"}]
        )

    stats = {
        "users_count": users_count,
        "nasa_images_count": images_count,
    }
    return render_template("admin/dashboard.html", stats=stats)


@admin_bp.route("/logs")
@login_required
def list_logs():
    log_dir = current_app.config.get("LOG_DIR")
    if not log_dir or not os.path.isdir(log_dir):
        files = []
    else:
        files = sorted([f for f in os.listdir(log_dir) if f.endswith(".log")])
    return render_template("admin/logs.html", files=files, content=None, selected=None)


@admin_bp.route("/logs/<path:filename>")
@login_required
def view_log(filename):
    log_dir = current_app.config.get("LOG_DIR")
    if not log_dir:
        abort(404)

    # Sécurité: empêcher l'évasion du répertoire
    safe_base = Path(log_dir).resolve()
    target = (safe_base / filename).resolve()
    if not str(target).startswith(str(safe_base)) or target.suffix != ".log" or not target.exists():
        abort(404)

    # Lire uniquement les dernières ~2000 lignes/100KB pour éviter de gros fichiers
    try:
        content = _tail_file(str(target), max_bytes=100_000)
    except Exception:
        content = "(Impossible de lire le fichier de log)"

    files = sorted([f for f in os.listdir(log_dir) if f.endswith(".log")])
    return render_template("admin/logs.html", files=files, content=content, selected=filename)


def _tail_file(path, max_bytes=100_000):
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        if size > max_bytes:
            f.seek(-max_bytes, os.SEEK_END)
        data = f.read()
    try:
        return data.decode("utf-8", errors="replace")
    except Exception:
        return data.decode("latin-1", errors="replace")


@admin_bp.route("/ip")
@login_required
def show_ip():
    return f"Ton IP vue par Flask : {request.remote_addr}"
