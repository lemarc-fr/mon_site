import logging
import os
import subprocess
import threading
from flask import Blueprint, jsonify, request, abort, render_template, current_app
from functools import wraps
from .database import get_db

logger = logging.getLogger(__name__)

pages_bp  = Blueprint("pages",  __name__)
films_bp  = Blueprint("films",  __name__)
admin_bp  = Blueprint("admin",  __name__)


# ── Auth middleware ──────────────────────────────────────────────────────────

def require_admin(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get("X-Admin-Token", "")
        if token != current_app.config.get("ADMIN_TOKEN", ""):
            abort(401)
        return f(*args, **kwargs)
    return decorated


# ── Pages HTML ───────────────────────────────────────────────────────────────

@pages_bp.route("/")
def index():
    return render_template("index.html")

@pages_bp.route("/watch/<int:film_id>")
def watch(film_id):
    return render_template("watch.html", film_id=film_id)

@pages_bp.route("/admin")
def admin():
    return render_template("admin.html")


# ── API publique ─────────────────────────────────────────────────────────────

@films_bp.route("/films", methods=["GET"])
def list_films():
    db = get_db()
    rows = db.execute(
        "SELECT id, film_slot, titre, langue, sous_titres, notes FROM films ORDER BY film_slot"
    ).fetchall()
    return jsonify([dict(r) for r in rows])


@films_bp.route("/films/<int:film_id>", methods=["GET"])
def get_film(film_id):
    db = get_db()
    row = db.execute("SELECT * FROM films WHERE id = ?", (film_id,)).fetchone()
    if not row:
        abort(404)
    return jsonify(dict(row))


# ── API admin ────────────────────────────────────────────────────────────────

@admin_bp.route("/films", methods=["POST"])
@require_admin
def add_film():
    """
    Lance l'encodage d'un film.
    L'insertion en base se fait uniquement si le script réussit.
    Body JSON: { titre, langue, sous_titres, chemin_src, notes }
    """
    data = request.get_json(force=True)

    # Validation
    required = ("titre", "chemin_src")
    for field in required:
        if not data.get(field):
            return jsonify({"error": f"Champ requis: {field}"}), 400

    chemin = data["chemin_src"]
    if not os.path.isfile(chemin):
        return jsonify({"error": f"Fichier introuvable sur le serveur: {chemin}"}), 400

    db = get_db()

    # Trouver un slot libre
    max_slots = current_app.config.get("MAX_FILMS", 10)
    used = {r[0] for r in db.execute("SELECT film_slot FROM films").fetchall()}
    free_slots = [i for i in range(1, max_slots + 1) if i not in used]

    if not free_slots:
        return jsonify({"error": f"Limite de {max_slots} films atteinte"}), 409

    slot = free_slots[0]
    script = current_app.config.get("CHANGE_FILM_SCRIPT", "")

    logger.info(
        "Ajout film demandé: titre=%r, slot=%d, chemin=%r",
        data["titre"], slot, chemin,
    )

    # Thread d'encodage
    def encode(app, data, slot, chemin):
        with app.app_context():
            try:
                cmd = ["bash", script, str(slot), chemin]
                logger.info("[change_film] Lancement: %s", cmd)

                result = subprocess.run(
                    cmd,
                    check=True,
                    capture_output=True,
                )

                logger.info("[change_film] Succès slot %d", slot)
                if result.stdout:
                    logger.debug("[change_film] stdout: %s", result.stdout.decode())

                # Insertion en base UNIQUEMENT après succès
                db = get_db()
                cur = db.execute(
                    """INSERT INTO films (film_slot, titre, langue, sous_titres, chemin_src, notes)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (
                        slot,
                        data["titre"],
                        data.get("langue", "fr"),
                        int(data.get("sous_titres", 0)),
                        chemin,
                        data.get("notes", ""),
                    ),
                )
                db.commit()

                logger.info(
                    "[change_film] Film ajouté en base: id=%d, titre=%r, slot=%d",
                    cur.lastrowid, data["titre"], slot,
                )

            except subprocess.CalledProcessError as e:
                logger.error(
                    "[change_film] Erreur encodage slot %d: %s",
                    slot, e.stderr.decode(),
                )

    thread = threading.Thread(
        target=encode,
        args=(current_app._get_current_object(), data, slot, chemin),
        daemon=True
    )
    thread.start()

    return jsonify({
        "film_slot": slot,
        "status": "encoding_started"
    }), 202


@admin_bp.route("/films/<int:film_id>", methods=["PUT"])
@require_admin
def update_film(film_id):
    """Met à jour les métadonnées uniquement (pas de ré-encodage)."""
    data = request.get_json(force=True)
    allowed = ("titre", "langue", "sous_titres", "notes")
    fields = {k: v for k, v in data.items() if k in allowed}
    if not fields:
        return jsonify({"error": "Aucun champ modifiable fourni"}), 400

    set_clause = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [film_id]

    db = get_db()
    db.execute(
        f"UPDATE films SET {set_clause}, updated_at = datetime('now') WHERE id = ?",
        values,
    )
    db.commit()
    logger.info("Film mis à jour: id=%d, champs=%s", film_id, list(fields.keys()))
    return jsonify({"ok": True})


@admin_bp.route("/films/<int:film_id>", methods=["DELETE"])
@require_admin
def delete_film(film_id):
    db = get_db()
    row = db.execute("SELECT film_slot FROM films WHERE id = ?", (film_id,)).fetchone()
    if not row:
        abort(404)

    slot = row["film_slot"]
    video_dir = current_app.config.get("VIDEO_DIR", "video")

    # Supprimer les fichiers encodés
    for ext in ("mp4", "vtt"):
        path = os.path.join(video_dir, f"film_{slot}.{ext}")
        if os.path.exists(path):
            os.remove(path)

    db.execute("DELETE FROM films WHERE id = ?", (film_id,))
    db.commit()
    logger.info("Film supprimé: id=%d, slot=%d", film_id, slot)
    return jsonify({"ok": True})


@admin_bp.route("/archive", methods=["GET"])
@require_admin
def list_archive():
    """Liste les fichiers vidéo présents dans ARCHIVE_DIR."""
    archive_dir = current_app.config.get("ARCHIVE_DIR", "")
    if not os.path.isdir(archive_dir):
        return jsonify({"error": f"Dossier archive introuvable: {archive_dir}"}), 404

    extensions = {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".m4v"}
    files = []
    for name in sorted(os.listdir(archive_dir)):
        ext = os.path.splitext(name)[1].lower()
        if ext in extensions:
            full = os.path.join(archive_dir, name)
            files.append({
                "name": name,
                "path": full,
                "size_mb": round(os.path.getsize(full) / (1024 * 1024), 1),
            })
    return jsonify(files)


@admin_bp.route("/slots", methods=["GET"])
@require_admin
def get_slots():
    """Retourne l'état des slots (libres / occupés)."""
    max_slots = current_app.config.get("MAX_FILMS", 10)
    db = get_db()
    rows = db.execute("SELECT film_slot, titre FROM films").fetchall()
    used = {r["film_slot"]: r["titre"] for r in rows}
    slots = [
        {"slot": i, "libre": i not in used, "titre": used.get(i)}
        for i in range(1, max_slots + 1)
    ]
    return jsonify(slots)