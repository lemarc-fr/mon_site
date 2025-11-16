from flask import Blueprint, render_template, request, redirect, url_for, send_from_directory, current_app
import os
import zipfile
from datetime import datetime
from app.utils.stats_final import analyser_chat_whatsapp

from app.models.whatsapp_model import db, WhatsappUpload

whatsapp_bp = Blueprint("whatsapp", __name__,
                        template_folder="../templates/whatsapp",
                        static_folder="../static/whatsapp"
                        )

EXPORT_DIR = "app/static/whatsapp/whatsapp_export"

@whatsapp_bp.route("/", methods=["GET"])
def whatsapp_form():
    current_app.whatsapp_logger.info(f"[{request.remote_addr}] à ouvert la page whatsapp")
    return render_template("whatsapp.html")

@whatsapp_bp.route('/image/<int:upload_id>/<path:filename>')
def whatsapp_image(upload_id, filename):
    base_path = os.path.join(EXPORT_DIR, str(upload_id), 'sortie')
    return send_from_directory(base_path, filename)

@whatsapp_bp.route("/upload", methods=["POST"])
def upload():
    try :
        author = request.form.get("author")
        date_str = request.form.get("start_date")
        zipfile_obj = request.files.get("zipfile")
        password = request.form.get("password")
        chat_name = request.form.get("chat_name")
        chat_os = request.form.get("os")
        cur_date = datetime.now()
    except :
        return render_template("whatsapp.html", error="Tous les champs sont requis.")

    try:
        start_date = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return render_template("whatsapp.html", error="Format de date invalide.")

    if not zipfile_obj or not zipfile_obj.filename.lower().endswith(".zip"):
        return render_template("whatsapp.html", error="Le fichier doit être une archive .zip.")

    # Enregistrement en base avec SQLAlchemy
    upload_entry = WhatsappUpload(
        author=author,
        start_date=start_date,
        password=password,
        chat_name=chat_name,
        chat_os=chat_os,
        cur_date=cur_date
    )
    db.session.add(upload_entry)
    db.session.commit()
    upload_id = upload_entry.id

    # Sauvegarde du fichier
    export_path = os.path.join(EXPORT_DIR, str(upload_id))
    os.makedirs(export_path, exist_ok=True)

    zip_path = os.path.join(export_path, "discussion.zip")
    zipfile_obj.save(zip_path)

    def is_safe_path(base_path, target):
        return os.path.realpath(target).startswith(os.path.realpath(base_path))

    with zipfile.ZipFile(zip_path, "r") as zip_ref:
        for member in zip_ref.namelist():
            member_path = os.path.join(export_path, member)
            if not is_safe_path(export_path, member_path):
                return render_template("whatsapp.html", error="Archive ZIP invalide ou potentiellement dangereuse.")
        zip_ref.extractall(export_path)

    # Recherche du fichier texte
    txt_file = next((f for f in os.listdir(export_path) if f.lower().endswith(".txt")), None)
    if not txt_file:
        return render_template("whatsapp.html", error="Aucun fichier .txt trouvé dans le zip.")

    txt_path = os.path.join(export_path, txt_file)

    # Analyse du fichier
    output_dir = os.path.join(export_path, "sortie")
    os.makedirs(output_dir, exist_ok=True)

    analyser_chat_whatsapp(txt_path, start_date, output_dir)
    current_app.whatsapp_logger.info(f"[{request.remote_addr}] à uploade qqch")
    return redirect(url_for("whatsapp.stats", upload_id=upload_id))


@whatsapp_bp.route("/stats/<int:upload_id>", methods=["GET", "POST"])
def stats(upload_id):
    upload_entry = WhatsappUpload.query.get(upload_id)

    if not upload_entry:
        return "Projet introuvable", 404

    project_name_template = f"{upload_entry.author} ({upload_entry.chat_name})"

    if request.method == "POST":
        user_password = request.form.get("password")
        if not user_password or user_password != upload_entry.password:
            return render_template("whatsapp_password.html", project_name=project_name_template, error="Mot de passe incorrect.")
    else:
        return render_template("whatsapp_password.html", project_name=project_name_template)

    export_path = os.path.join(EXPORT_DIR, str(upload_id), "sortie")
    if not os.path.exists(export_path):
        return f"Aucune sortie trouvée pour l’export de {upload_entry.author} ({upload_entry.chat_name})", 404

    images = [f for f in os.listdir(export_path) if f.lower().endswith((".png", ".jpg"))]
    textes = [f for f in os.listdir(export_path) if f.lower().endswith(".txt")]

    textes_contenu = []
    for txt in textes:
        with open(os.path.join(export_path, txt), "r", encoding="utf-8") as f:
            textes_contenu.append((txt, f.read()))

    return render_template(
        "whatsapp_stats.html",
        upload_id=upload_id,
        project_name=project_name_template,
        image_urls=images,
        textes=textes_contenu
    )
