"""
film_stream.py — Catalogue et lecture de films (préfixe /stream).

Les vidéos encodées (film_N.mp4 + film_N.vtt) sont dans FILM_STREAM_VIDEO_DIR,
sous app/static : Nginx les sert directement en production.
"""

import logging
import os
import subprocess
import threading
from flask import Blueprint, jsonify, request, abort, render_template, current_app
from functools import wraps
from app.utils.film_stream_db import close_db, get_db, init_db

logger = logging.getLogger("film_stream")

film_stream_bp = Blueprint("film_stream", __name__)


@film_stream_bp.record_once
def _init_storage(state):
    app = state.app
    init_db(app.config["FILM_STREAM_DATABASE"])
    os.makedirs(app.config["FILM_STREAM_VIDEO_DIR"], exist_ok=True)
    app.teardown_appcontext(close_db)

# Verrou global pour l'attribution des slots (évite les doublons lors d'ajouts simultanés)
_slot_lock = threading.Lock()


# ── Auth middleware ──────────────────────────────────────────────────────────

def require_admin(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get("X-Admin-Token", "")
        if token != current_app.config["FILM_STREAM_ADMIN_TOKEN"]:
            abort(401)
        return f(*args, **kwargs)
    return decorated


# ── Pages HTML ───────────────────────────────────────────────────────────────

@film_stream_bp.route("/")
def index():
    return render_template("film_stream/index.html")

@film_stream_bp.route("/watch/<int:film_id>")
def watch(film_id):
    return render_template("film_stream/watch.html", film_id=film_id)

@film_stream_bp.route("/admin")
def admin():
    return render_template("film_stream/admin.html")


# ── API publique ─────────────────────────────────────────────────────────────

@film_stream_bp.route("/api/films", methods=["GET"])
def list_films():
    db = get_db()
    rows = db.execute(
        "SELECT id, film_slot, titre, langue, sous_titres, notes FROM films WHERE status = 'ready' ORDER BY film_slot"
    ).fetchall()
    return jsonify([dict(r) for r in rows])


@film_stream_bp.route("/api/films/<int:film_id>", methods=["GET"])
def get_film(film_id):
    db = get_db()
    row = db.execute("SELECT * FROM films WHERE id = ?", (film_id,)).fetchone()
    if not row:
        abort(404)
    return jsonify(dict(row))


# ── API admin ────────────────────────────────────────────────────────────────

@film_stream_bp.route("/api/admin/films", methods=["POST"])
@require_admin
def add_film():
    """
    Lance l'encodage d'un film.
    Le slot est réservé immédiatement en base (status='encoding') pour éviter
    les conflits lors d'ajouts simultanés. Le status passe à 'ready' après
    l'encodage, ou la ligne est supprimée en cas d'échec.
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

    max_slots = current_app.config["FILM_STREAM_MAX_FILMS"]
    script = current_app.config["FILM_STREAM_SCRIPT"]

    # Réservation atomique du slot : le verrou évite qu'un second appel concurrent
    # lise les mêmes slots libres avant que le premier ait inséré sa ligne.
    with _slot_lock:
        db = get_db()
        # Tous les statuts (encoding + ready) sont comptés : un slot en cours
        # d'encodage est déjà réservé et ne doit pas être réattribué.
        used = {r[0] for r in db.execute("SELECT film_slot FROM films").fetchall()}
        free_slots = [i for i in range(1, max_slots + 1) if i not in used]

        if not free_slots:
            return jsonify({"error": f"Limite de {max_slots} films atteinte"}), 409

        slot = free_slots[0]

        # Insertion immédiate pour réserver le slot (état transitoire)
        cur = db.execute(
            """INSERT INTO films (film_slot, titre, langue, sous_titres, chemin_src, notes, status)
               VALUES (?, ?, ?, ?, ?, ?, 'encoding')""",
            (
                slot,
                data["titre"],
                data.get("langue", "fr"),
                int(data.get("sous_titres", 0)),
                chemin,
                data.get("notes", ""),
            ),
        )
        film_id = cur.lastrowid
        db.commit()

    logger.info(
        "Ajout film demandé: titre=%r, slot=%d, chemin=%r (id=%d)",
        data["titre"], slot, chemin, film_id,
    )

    # Thread d'encodage
    def encode(app, data, slot, film_id, chemin):
        with app.app_context():
            try:
                cmd = ["bash", script, str(slot), chemin]
                logger.info("[change_film] Lancement: %s", cmd)

                result = subprocess.run(
                    cmd,
                    check=True,
                    capture_output=True,
                    env={
                        **os.environ,
                        "VIDEO_DIR": app.config["FILM_STREAM_VIDEO_DIR"],
                        "ARCHIVE_DIR": app.config["FILM_STREAM_ARCHIVE_DIR"],
                    },
                )

                logger.info("[change_film] Succès slot %d", slot)
                if result.stdout:
                    logger.debug("[change_film] stdout: %s", result.stdout.decode())

                # Passage à l'état 'ready' après succès
                db = get_db()
                cur2 = db.execute(
                    "UPDATE films SET status = 'ready', updated_at = datetime('now') WHERE id = ?",
                    (film_id,),
                )
                db.commit()

                if cur2.rowcount:
                    logger.info(
                        "[change_film] Film prêt: id=%d, titre=%r, slot=%d",
                        film_id, data["titre"], slot,
                    )
                else:
                    logger.warning(
                        "[change_film] Film id=%d supprimé pendant l'encodage (slot %d) – ignoré",
                        film_id, slot,
                    )

            except subprocess.CalledProcessError as e:
                logger.error(
                    "[change_film] Erreur encodage slot %d: %s",
                    slot, e.stderr.decode(),
                )
                # Suppression de la réservation en cas d'échec
                try:
                    db = get_db()
                    db.execute("DELETE FROM films WHERE id = ?", (film_id,))
                    db.commit()
                    logger.info("[change_film] Réservation slot %d annulée (id=%d)", slot, film_id)
                except Exception as ex:
                    logger.error("[change_film] Impossible de supprimer la réservation id=%d: %s", film_id, ex)

    thread = threading.Thread(
        target=encode,
        args=(current_app._get_current_object(), data, slot, film_id, chemin),
        daemon=True
    )
    thread.start()

    return jsonify({
        "film_slot": slot,
        "status": "encoding_started"
    }), 202


@film_stream_bp.route("/api/admin/films/<int:film_id>", methods=["PUT"])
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


@film_stream_bp.route("/api/admin/films/<int:film_id>", methods=["DELETE"])
@require_admin
def delete_film(film_id):
    db = get_db()
    row = db.execute("SELECT film_slot FROM films WHERE id = ?", (film_id,)).fetchone()
    if not row:
        abort(404)

    slot = row["film_slot"]
    video_dir = current_app.config["FILM_STREAM_VIDEO_DIR"]

    # Supprimer les fichiers encodés
    for ext in ("mp4", "vtt"):
        path = os.path.join(video_dir, f"film_{slot}.{ext}")
        if os.path.exists(path):
            os.remove(path)

    db.execute("DELETE FROM films WHERE id = ?", (film_id,))
    db.commit()
    logger.info("Film supprimé: id=%d, slot=%d", film_id, slot)
    return jsonify({"ok": True})


@film_stream_bp.route("/api/admin/archive", methods=["GET"])
@require_admin
def list_archive():
    """Liste les fichiers vidéo présents dans ARCHIVE_DIR."""
    archive_dir = current_app.config["FILM_STREAM_ARCHIVE_DIR"]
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


@film_stream_bp.route("/api/admin/slots", methods=["GET"])
@require_admin
def get_slots():
    """Retourne l'état des slots (libres / en cours d'encodage / prêts)."""
    max_slots = current_app.config["FILM_STREAM_MAX_FILMS"]
    db = get_db()
    rows = db.execute("SELECT id, film_slot, titre, status FROM films").fetchall()
    used = {r["film_slot"]: {"id": r["id"], "titre": r["titre"], "status": r["status"]} for r in rows}
    slots = [
        {
            "slot": i,
            "libre": i not in used,
            "id": used[i]["id"] if i in used else None,
            "titre": used[i]["titre"] if i in used else None,
            "status": used[i]["status"] if i in used else None,
        }
        for i in range(1, max_slots + 1)
    ]
    return jsonify(slots)