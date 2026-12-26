"""
film_stream.py — Catalogue et lecture de films (préfixe /stream).

Avec R2, le navigateur lit et envoie les vidéos directement dans le bucket (films/film_N.mp4
et .vtt), et l'encodage se fait avant l'envoi, sur son ordinateur. Sans R2, les vidéos sont
dans FILM_STREAM_VIDEO_DIR et l'encodage tourne sur le serveur.
"""

import hmac
import logging
import os
import subprocess
import threading
from functools import wraps

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    jsonify,
    render_template,
    request,
    stream_with_context,
    url_for,
)
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.models import db
from app.models.film import Film
from app.utils.stockage import QuotaDepasse, r2_actif, stockage

logger = logging.getLogger("film_stream")

film_stream_bp = Blueprint("film_stream", __name__)


@film_stream_bp.record_once
def _init_storage(state):
    if not r2_actif(state.app.config) and not os.environ.get("VERCEL"):
        os.makedirs(state.app.config["FILM_STREAM_VIDEO_DIR"], exist_ok=True)


def stockage_films():
    return stockage("films/", current_app.config["FILM_STREAM_VIDEO_DIR"])


# ── Auth middleware ──────────────────────────────────────────────────────────


def require_admin(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        attendu = current_app.config["FILM_STREAM_ADMIN_TOKEN"]
        token = request.headers.get("X-Admin-Token", "")
        if not attendu or not hmac.compare_digest(token.encode(), attendu.encode()):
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
    return render_template("film_stream/admin.html", envoi_direct=stockage_films().distant)


# ── API publique ─────────────────────────────────────────────────────────────


@film_stream_bp.route("/api/films", methods=["GET"])
def list_films():
    films = Film.query.filter_by(status="ready").order_by(Film.film_slot).all()
    champs = ("id", "film_slot", "titre", "langue", "sous_titres", "notes")
    return jsonify([{c: getattr(f, c) for c in champs} for f in films])


@film_stream_bp.route("/api/films/<int:film_id>", methods=["GET"])
def get_film(film_id):
    film = db.get_or_404(Film, film_id)
    source = stockage_films()
    if source.distant:
        video = source.lien(f"film_{film.film_slot}.mp4")
        # Le lecteur charge les sous-titres par script : même domaine que la page
        vtt = url_for("film_stream.sous_titres", film_id=film.id)
    else:
        base = url_for("static", filename="film_stream/video/")
        video = f"{base}film_{film.film_slot}.mp4"
        vtt = f"{base}film_{film.film_slot}.vtt"
    return jsonify({**film.to_dict(), "url_video": video, "url_sous_titres": vtt})


@film_stream_bp.route("/api/films/<int:film_id>/sous_titres.vtt")
def sous_titres(film_id):
    film = db.get_or_404(Film, film_id)
    source = stockage_films()
    nom = f"film_{film.film_slot}.vtt"
    if not source.est_fichier(nom):
        abort(404)
    return Response(stream_with_context(source.lire(nom)), content_type="text/vtt; charset=utf-8")


# ── API admin ────────────────────────────────────────────────────────────────


def _reserver_slot(data, chemin):
    """Réserve le premier emplacement libre (status « encoding »), ou None s'il n'y en a plus.

    L'unicité de film_slot en base évite les doublons lors d'ajouts simultanés.
    """
    for _ in range(3):
        pris = {slot for (slot,) in db.session.query(Film.film_slot)}
        maximum = current_app.config["FILM_STREAM_MAX_FILMS"]
        libres = [i for i in range(1, maximum + 1) if i not in pris]
        if not libres:
            return None
        film = Film(
            film_slot=libres[0],
            titre=data["titre"],
            langue=data.get("langue", "fr"),
            sous_titres=int(data.get("sous_titres", 0)),
            chemin_src=chemin,
            notes=data.get("notes", ""),
            status="encoding",
        )
        db.session.add(film)
        try:
            db.session.commit()
            return film
        except IntegrityError:
            db.session.rollback()
    return None


@film_stream_bp.route("/api/admin/films", methods=["POST"])
@require_admin
def add_film():
    """
    Ajoute un film.  Body JSON: { titre, langue, sous_titres, notes, chemin_src }

    Avec R2 : réserve l'emplacement et retourne les liens d'envoi ; le navigateur envoie les
    fichiers (taille_video et taille_sous_titres, en octets) puis appelle /pret.
    Sans R2 : encode le fichier chemin_src du serveur.
    """
    data = request.get_json(force=True)
    source = stockage_films()

    for field in ("titre",) if source.distant else ("titre", "chemin_src"):
        if not data.get(field):
            return jsonify({"error": f"Champ requis: {field}"}), 400

    chemin = data.get("chemin_src") or ""
    if not source.distant and not os.path.isfile(chemin):
        return jsonify({"error": f"Fichier introuvable sur le serveur: {chemin}"}), 400

    if source.distant:
        try:
            taille_video = int(data.get("taille_video", 0))
            taille_vtt = int(data.get("taille_sous_titres", 0))
        except (TypeError, ValueError):
            taille_video = 0
        if taille_video <= 0 or taille_vtt < 0:
            return jsonify({"error": "Taille des fichiers invalide"}), 400
        try:
            source.verifier_quota(taille_video + taille_vtt)
        except QuotaDepasse as e:
            return jsonify({"error": str(e)}), 507

    film = _reserver_slot(data, chemin)
    if film is None:
        maximum = current_app.config["FILM_STREAM_MAX_FILMS"]
        return jsonify({"error": f"Limite de {maximum} films atteinte"}), 409
    logger.info(
        "Ajout film demandé: titre=%r, slot=%d (id=%d)", film.titre, film.film_slot, film.id
    )

    if source.distant:
        return jsonify(
            {
                "id": film.id,
                "film_slot": film.film_slot,
                "status": "envoi",
                "envoi_video": source.lien_envoi(f"film_{film.film_slot}.mp4", taille_video),
                "envoi_sous_titres": source.lien_envoi(f"film_{film.film_slot}.vtt", taille_vtt),
            }
        ), 201

    threading.Thread(
        target=_encoder,
        args=(current_app._get_current_object(), film.id, film.film_slot, chemin),
        daemon=True,
    ).start()
    return jsonify({"film_slot": film.film_slot, "status": "encoding_started"}), 202


def _encoder(app, film_id, slot, chemin):
    """Encodage en arrière-plan : le film passe à « ready », ou la réservation est annulée."""
    with app.app_context():
        cmd = ["bash", app.config["FILM_STREAM_SCRIPT"], str(slot), chemin]
        logger.info("[change_film] Lancement: %s", cmd)
        try:
            subprocess.run(
                cmd,
                check=True,
                capture_output=True,
                env={
                    **os.environ,
                    "VIDEO_DIR": app.config["FILM_STREAM_VIDEO_DIR"],
                    "ARCHIVE_DIR": app.config["FILM_STREAM_ARCHIVE_DIR"],
                },
            )
        except subprocess.CalledProcessError as e:
            logger.error("[change_film] Erreur encodage slot %d: %s", slot, e.stderr.decode())
            Film.query.filter_by(id=film_id).delete()
            db.session.commit()
            return
        if _marquer_pret(film_id):
            logger.info("[change_film] Film prêt: id=%d, slot=%d", film_id, slot)
        else:
            logger.warning("[change_film] Film id=%d supprimé pendant l'encodage", film_id)


def _marquer_pret(film_id):
    modifies = Film.query.filter_by(id=film_id).update(
        {"status": "ready", "updated_at": func.current_timestamp().cast(db.Text)},
        synchronize_session=False,
    )
    db.session.commit()
    return modifies


@film_stream_bp.route("/api/admin/films/<int:film_id>/pret", methods=["POST"])
@require_admin
def film_pret(film_id):
    """Fin de l'envoi vers R2 : le film devient visible si sa vidéo est bien arrivée."""
    film = db.get_or_404(Film, film_id)
    if not stockage_films().est_fichier(f"film_{film.film_slot}.mp4"):
        return jsonify({"error": "La vidéo n'est pas arrivée dans le stockage"}), 409
    _marquer_pret(film_id)
    return jsonify({"ok": True})


@film_stream_bp.route("/api/admin/films/<int:film_id>", methods=["PUT"])
@require_admin
def update_film(film_id):
    """Met à jour les métadonnées uniquement (pas de ré-encodage)."""
    data = request.get_json(force=True)
    allowed = ("titre", "langue", "sous_titres", "notes")
    fields = {k: v for k, v in data.items() if k in allowed}
    if not fields:
        return jsonify({"error": "Aucun champ modifiable fourni"}), 400

    Film.query.filter_by(id=film_id).update(
        {**fields, "updated_at": func.current_timestamp().cast(db.Text)},
        synchronize_session=False,
    )
    db.session.commit()
    logger.info("Film mis à jour: id=%d, champs=%s", film_id, list(fields.keys()))
    return jsonify({"ok": True})


@film_stream_bp.route("/api/admin/films/<int:film_id>", methods=["DELETE"])
@require_admin
def delete_film(film_id):
    film = db.get_or_404(Film, film_id)
    slot = film.film_slot
    source = stockage_films()
    for ext in ("mp4", "vtt"):
        source.supprimer(f"film_{slot}.{ext}")

    db.session.delete(film)
    db.session.commit()
    logger.info("Film supprimé: id=%d, slot=%d", film_id, slot)
    return jsonify({"ok": True})


@film_stream_bp.route("/api/admin/archive", methods=["GET"])
@require_admin
def list_archive():
    """Liste les fichiers vidéo présents dans ARCHIVE_DIR (sans R2)."""
    archive_dir = current_app.config["FILM_STREAM_ARCHIVE_DIR"]
    if not os.path.isdir(archive_dir):
        return jsonify({"error": f"Dossier archive introuvable: {archive_dir}"}), 404

    extensions = {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".m4v"}
    files = []
    for name in sorted(os.listdir(archive_dir)):
        ext = os.path.splitext(name)[1].lower()
        if ext in extensions:
            full = os.path.join(archive_dir, name)
            files.append(
                {
                    "name": name,
                    "path": full,
                    "size_mb": round(os.path.getsize(full) / (1024 * 1024), 1),
                }
            )
    return jsonify(files)


@film_stream_bp.route("/api/admin/slots", methods=["GET"])
@require_admin
def get_slots():
    """Retourne l'état des slots (libres / en cours d'encodage ou d'envoi / prêts)."""
    used = {f.film_slot: f for f in Film.query.all()}
    slots = []
    for i in range(1, current_app.config["FILM_STREAM_MAX_FILMS"] + 1):
        film = used.get(i)
        slots.append(
            {
                "slot": i,
                "libre": film is None,
                "id": film.id if film else None,
                "titre": film.titre if film else None,
                "status": film.status if film else None,
            }
        )
    return jsonify(slots)
