import os

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    make_response,
    redirect,
    render_template,
    request,
    send_file,
    stream_with_context,
)

from app.utils.stockage import CheminInterdit, flux_zip, stockage

drive_bp = Blueprint(
    "drive", __name__, template_folder="../templates/drive", static_folder="../static/drive"
)

# Dossier du drive sur le disque, utilisé quand R2 n'est pas configuré
BASE_DRIVE = os.path.join(os.path.dirname(__file__), "..", "static", "drive", "drive")
BASE_DRIVE = os.path.realpath(BASE_DRIVE)

APERCU_BINAIRE = {".jpg", ".jpeg", ".png", ".gif", ".pdf"}
APERCU_TEXTE = {".txt", ".md", ".csv", ".html", ".js", ".py", ".cpp", ".h", ".c"}


def stockage_drive():
    return stockage("drive/", BASE_DRIVE)


@drive_bp.errorhandler(CheminInterdit)
def chemin_interdit(_e):
    return "Chemin interdit", 403


@drive_bp.route("/")
def drive():
    source = stockage_drive()
    rel_path = request.args.get("path", "")
    preview = request.args.get("preview")

    if preview and "/" in preview and not rel_path:
        rel_path = os.path.dirname(preview)
        preview = os.path.basename(preview)

    # empêche ../
    if ".." in rel_path:
        abort(403)
    if not source.est_dossier(rel_path):
        abort(404)

    items = [
        {
            "name": nom,
            "is_dir": est_dossier,
            "path": os.path.join(rel_path, nom).replace("\\", "/"),
        }
        for nom, est_dossier in source.lister(rel_path)
        if "git" not in nom.lower()
    ]
    items.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))
    current_app.drive_logger.info(f"[{request.remote_addr}] Accès dossier: /{rel_path}")

    return render_template("drive.html", items=items, preview=preview, rel_path=rel_path)


def _reponse_zip(source, fichiers, nom):
    reponse = Response(stream_with_context(flux_zip(source, fichiers)), mimetype="application/zip")
    reponse.headers.set("Content-Disposition", "attachment", filename=nom)
    return reponse


@drive_bp.route("/drive_download")
def drive_download():
    source = stockage_drive()
    path = request.args.get("path", "").strip("/")

    if source.est_fichier(path):
        if source.distant:
            return redirect(source.lien(path, telecharger=True))
        return send_file(source.chemin_local(path), as_attachment=True)
    if not source.est_dossier(path):
        abort(404)

    # Dossier : ZIP, avec des noms relatifs à ce dossier
    prefixe = f"{path}/" if path else ""
    fichiers = [(f, f[len(prefixe) :]) for f in source.fichiers(path)]
    return _reponse_zip(source, fichiers, f"{os.path.basename(path) or 'drive'}.zip")


@drive_bp.route("/drive_download_bulk", methods=["POST"])
def drive_download_bulk():
    source = stockage_drive()
    selected_paths = request.form.getlist("selected_paths")
    if not selected_paths:
        abort(400)

    fichiers = []
    for rel_path in selected_paths:
        rel_path = rel_path.strip("/")
        try:
            if source.est_fichier(rel_path):
                fichiers.append((rel_path, rel_path))
            elif source.est_dossier(rel_path):
                fichiers += [(f, f) for f in source.fichiers(rel_path)]
        except CheminInterdit:
            continue

    current_app.drive_logger.info(
        f"[{request.remote_addr}] Téléchargement : {len(selected_paths)} fichiers sélectionnés"
    )
    return _reponse_zip(source, fichiers, "selection.zip")


@drive_bp.route("/drive_preview")
def drive_preview():
    source = stockage_drive()
    path = request.args.get("path", "")
    if not source.est_fichier(path):
        abort(404)
    ext = os.path.splitext(path)[1].lower()

    if ext in APERCU_BINAIRE:
        if source.distant:
            return redirect(source.lien(path))
        return send_file(source.chemin_local(path))

    # Lus par fetch() (ou par Basthon) : servis par Flask, pour rester sur le même domaine
    contenu = stream_with_context(source.lire(path))
    if ext == ".ipynb":
        resp = make_response(contenu)
        resp.headers["Content-Type"] = "application/json"
        resp.headers["Access-Control-Allow-Origin"] = "https://notebook.basthon.fr"
        return resp
    if ext == ".docx":
        return Response(contenu, mimetype="application/octet-stream")
    if ext in APERCU_TEXTE:
        # text/plain : un fichier .html du drive ne doit pas s'exécuter sur le domaine du site
        resp = Response(contenu, content_type="text/plain; charset=utf-8")
        resp.headers["X-Content-Type-Options"] = "nosniff"
        return resp
    abort(415)
