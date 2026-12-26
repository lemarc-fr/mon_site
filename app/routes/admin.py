import os
import unicodedata
from functools import wraps
from pathlib import Path

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required

from app.models.user import User
from app.utils.stockage import QuotaDepasse

from . import drive as drive_routes

admin_bp = Blueprint(
    "admin", __name__, template_folder="../templates/admin", static_folder="../static/admin"
)


def admin_required(view):
    """Réserve une vue aux administrateurs, en plus du contrôle global des routes /admin."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.has_role("admin"):
            abort(401)
        return view(*args, **kwargs)

    return wrapped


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
    return render_template(
        "admin/logs.html", files=files, content=None, selected=None, sur_vercel=not log_dir
    )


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


@admin_bp.route("/upload", methods=["GET", "POST"])
@login_required
@admin_required
def upload():
    """Ajoute des documents dans un dossier du drive."""
    source = drive_routes.stockage_drive()
    folders = _drive_folders(source)

    if request.method == "POST":
        if source.distant:
            abort(405)  # avec R2, le navigateur envoie directement (upload_lien)
        base = source.base
        folder = request.form.get("folder", "")
        files = [f for f in request.files.getlist("files") if f and f.filename]
        if folder not in folders:
            flash("Dossier de destination invalide.")
            return redirect(url_for("admin.upload"))
        if not files:
            flash("Aucun fichier sélectionné.")
            return redirect(url_for("admin.upload", folder=folder))

        target_dir = os.path.realpath(os.path.join(base, folder))
        for file in files:
            name = _safe_filename(file.filename)
            if name is None:
                flash(f"« {file.filename} » : nom de fichier invalide.")
                continue
            destination = os.path.join(target_dir, name)
            if not os.path.realpath(destination).startswith(base + os.sep):
                flash(f"« {name} » : emplacement refusé.")
                continue
            if os.path.exists(destination):
                flash(f"« {name} » existe déjà dans ce dossier, il n'a pas été remplacé.")
                continue
            file.save(destination)
            current_app.drive_logger.info(
                f"[{request.remote_addr}] Upload par {current_user.username} : {destination}"
            )
            flash(f"« {name} » a été ajouté au drive.", "success")
            if "git" in name.lower():
                flash(
                    f"« {name} » contient « git » : l'explorateur du drive ne l'affichera pas.",
                    "warning",
                )
        return redirect(url_for("admin.upload", folder=folder))

    selected = request.args.get("folder", "")
    return render_template(
        "admin/upload.html", folders=folders, selected=selected, envoi_direct=source.distant
    )


@admin_bp.route("/upload/lien", methods=["POST"])
@login_required
@admin_required
def upload_lien():
    """Lien d'envoi direct vers R2 pour un fichier.  Body JSON : {folder, name, size}"""
    source = drive_routes.stockage_drive()
    if not source.distant:
        abort(404)
    data = request.get_json(silent=True) or {}
    folder = data.get("folder", "")
    name = _safe_filename(str(data.get("name", "")))
    size = data.get("size")
    if folder not in _drive_folders(source):
        return jsonify(error="Dossier de destination invalide."), 400
    if name is None:
        return jsonify(error="Nom de fichier invalide."), 400
    if not isinstance(size, int) or size < 0:
        return jsonify(error="Taille de fichier invalide."), 400

    destination = f"{folder}/{name}" if folder else name
    if source.est_fichier(destination):
        return jsonify(error=f"« {name} » existe déjà dans ce dossier."), 409
    try:
        source.verifier_quota(size)
    except QuotaDepasse as e:
        return jsonify(error=str(e)), 507
    current_app.drive_logger.info(
        f"[{request.remote_addr}] Upload par {current_user.username} : {destination}"
    )
    source.oublier_cache()
    return jsonify(url=source.lien_envoi(destination, size), name=name)


def _drive_folders(source):
    """Dossiers du drive en chemins relatifs ("" pour la racine), sauf ceux masqués par le drive."""
    visibles = [
        dossier
        for dossier in source.dossiers()
        if not any("git" in d.lower() or d.startswith(".") for d in dossier.split("/"))
    ]
    return sorted(["", *visibles], key=str.lower)


def _safe_filename(filename):
    """Nom de fichier sans chemin ni caractère de contrôle (les accents sont conservés), ou None."""
    name = unicodedata.normalize("NFC", filename).replace("\\", "/").split("/")[-1]
    name = "".join(c for c in name if c.isprintable()).strip()
    if not name or name.startswith("."):
        return None
    return name
