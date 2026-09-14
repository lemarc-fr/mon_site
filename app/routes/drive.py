import os
import zipfile
from io import BytesIO

from flask import Blueprint, abort, current_app, render_template, request, send_file, make_response

drive_bp = Blueprint(
    "drive", __name__, template_folder="../templates/drive", static_folder="../static/drive"
)

# Le dossier DRIVE réel
BASE_DRIVE = os.path.join(os.path.dirname(__file__), "..", "static", "drive", "drive")
BASE_DRIVE = os.path.realpath(BASE_DRIVE)


@drive_bp.route("/")
def drive():
    current_app.drive_logger.debug(f"BASE_DRIVE défini sur {BASE_DRIVE}")

    rel_path = request.args.get("path", "")
    preview = request.args.get("preview")

    if preview and "/" in preview and not rel_path:
        rel_path = os.path.dirname(preview)
        preview = os.path.basename(preview)

    # empêche ../
    if ".." in rel_path:
        abort(403)
    # reconstruit le chemin absolu
    current_path = os.path.realpath(os.path.join(BASE_DRIVE, rel_path))

    # empêche de sortir du drive
    if not current_path.startswith(BASE_DRIVE):
        abort(403)

    # vérifie que le dossier existe
    if not os.path.exists(current_path):
        abort(404)

    try:
        entries = os.listdir(current_path)
        items = [
            {
                "name": entry,
                "is_dir": os.path.isdir(os.path.join(current_path, entry)),
                "path": os.path.join(rel_path, entry).replace("\\", "/"),
            }
            for entry in entries
            if "git" not in entry.lower()
        ]
        items.sort(key=lambda x: (not x["is_dir"], x["name"].lower()))
        current_app.drive_logger.info(f"[{request.remote_addr}] Accès dossier: {current_path}")
    except Exception as e:
        current_app.drive_logger.error(f"[{request.remote_addr}] Erreur accès {current_path} : {e}")
        abort(500)

    return render_template("drive.html", items=items, preview=preview, rel_path=rel_path)


@drive_bp.route("/drive_download")
def drive_download():
    path = request.args.get("path")

    abs_path = os.path.realpath(os.path.join(BASE_DRIVE, path))

    if not abs_path.startswith(BASE_DRIVE):
        abort(403)

    if not os.path.exists(abs_path):
        abort(404)

    if os.path.isfile(abs_path):
        return send_file(abs_path, as_attachment=True)

    # ZIP dossier
    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zipf:
        for root, dirs, files in os.walk(abs_path):
            for f in files:
                file_path = os.path.join(root, f)
                arcname = os.path.relpath(file_path, abs_path)
                zipf.write(file_path, arcname)

    zip_buffer.seek(0)
    return send_file(
        zip_buffer, as_attachment=True, download_name=f"{os.path.basename(abs_path)}.zip"
    )


@drive_bp.route("/drive_download_bulk", methods=["POST"])
def drive_download_bulk():
    selected_paths = request.form.getlist("selected_paths")
    current_app.drive_logger.debug(f"selected_paths: {selected_paths}")

    if not selected_paths:
        abort(400)

    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        for rel_path in selected_paths:
            # chemin absolu correct
            safe_path = os.path.realpath(os.path.join(BASE_DRIVE, rel_path))

            # sécurité
            if not safe_path.startswith(BASE_DRIVE):
                continue

            if os.path.isdir(safe_path):
                for root, dirs, files in os.walk(safe_path):
                    for file in files:
                        abs_file_path = os.path.join(root, file)
                        arcname = os.path.relpath(abs_file_path, start=BASE_DRIVE)
                        zip_file.write(abs_file_path, arcname)
            elif os.path.isfile(safe_path):
                arcname = os.path.relpath(safe_path, start=BASE_DRIVE)
                zip_file.write(safe_path, arcname)

    zip_buffer.seek(0)
    current_app.drive_logger.info(
        f"[{request.remote_addr}] Téléchargement : {len(selected_paths)} fichiers sélectionnés"
    )

    return send_file(zip_buffer, as_attachment=True, download_name="selection.zip")

@drive_bp.route("/drive_preview")
def drive_preview():
    path = request.args.get("path")
    abs_path = os.path.realpath(os.path.join(BASE_DRIVE, path))

    if not abs_path.startswith(BASE_DRIVE):
        abort(403)
    ext = os.path.splitext(abs_path)[1].lower()

    if ext == ".ipynb":
        with open(abs_path, encoding="utf-8", errors="ignore") as f:
            content = f.read()
        resp = make_response(content)
        resp.headers["Content-Type"] = "application/json"
        resp.headers["Access-Control-Allow-Origin"] = "https://notebook.basthon.fr"
        return resp
    elif ext in [".jpg", ".jpeg", ".png", ".gif", ".pdf", ".docx"]:
        return send_file(abs_path)
    elif ext in [".txt", ".md", ".csv", ".html", ".js", ".py", ".cpp", ".h", ".c"]:
        with open(abs_path, encoding="utf-8", errors="ignore") as f:
            return f.read()
    else:
        abort(415)
