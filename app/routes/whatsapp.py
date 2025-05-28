from flask import Blueprint, render_template, request, redirect, url_for, send_from_directory
import os
import zipfile
import sqlite3
from datetime import datetime
from app.utils.stats_final import analyser_chat_whatsapp

whatsapp_bp = Blueprint("whatsapp", __name__)
EXPORT_DIR = "whatsapp_export"
DB_PATH = os.path.join("app", "instance", "database_blog.db")


@whatsapp_bp.route("/whatsapp", methods=["GET"])
def whatsapp_form():
    return render_template("whatsapp.html")

@whatsapp_bp.route('/whatsapp/image/<int:upload_id>/<path:filename>')
def whatsapp_image(upload_id, filename):
    base_path = os.path.join(os.getcwd(), 'whatsapp_export', str(upload_id), 'sortie')
    return send_from_directory(base_path, filename)

@whatsapp_bp.route("/whatsapp/upload", methods=["POST"])
def upload():
    nom = request.form.get("nom")
    date_str = request.form.get("start_date")
    zipfile_obj = request.files.get("zipfile")

    if not nom or not zipfile_obj or not date_str:
        return render_template("whatsapp.html", error="Tous les champs sont requis.")

    try:
        start_date = datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return render_template("whatsapp.html", error="Format de date invalide.")

    # Étape 1 : enregistrer en base pour récupérer l'ID
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS whatsapp_uploads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nom TEXT, date_upload TEXT)""")
    cur.execute("INSERT INTO whatsapp_uploads (nom, date_upload) VALUES (?, ?)",
                (nom, datetime.now().isoformat()))
    conn.commit()
    upload_id = cur.lastrowid
    conn.close()

    # Étape 2 : enregistrer le fichier zip dans /whatsapp_export/<id>
    export_path = os.path.join(EXPORT_DIR, str(upload_id))
    os.makedirs(export_path, exist_ok=True)

    zip_path = os.path.join(export_path, "discussion.zip")
    zipfile_obj.save(zip_path)

    # Étape 3 : extraire le zip
    with zipfile.ZipFile(zip_path, "r") as zip_ref:
        zip_ref.extractall(export_path)

    # Étape 4 : détecter le fichier .txt
    txt_file = next((f for f in os.listdir(export_path) if f.endswith(".txt")), None)
    if not txt_file:
        return render_template("whatsapp.html", error="Aucun fichier .txt trouvé dans le zip.")

    txt_path = os.path.join(export_path, txt_file)

    # Étape 5 : lancer l’analyse
    output_dir = os.path.join(export_path, "sortie")
    os.makedirs(output_dir, exist_ok=True)

    analyser_chat_whatsapp(txt_path, start_date, output_dir)

    return redirect(url_for("whatsapp.stats", upload_id=upload_id))



@whatsapp_bp.route("/whatsapp/stats/<int:upload_id>")
def stats(upload_id):
    export_path = os.path.join(EXPORT_DIR, str(upload_id), "sortie")
    if not os.path.exists(export_path):
        return f"Aucune sortie trouvée pour l’upload ID {upload_id}", 404

    images = [f for f in os.listdir(export_path) if f.lower().endswith((".png", ".jpg"))]
    textes = [f for f in os.listdir(export_path) if f.lower().endswith(".txt")]

    image_urls = [f"/whatsapp_export/{upload_id}/sortie/{img}" for img in images]
    textes_contenu = []
    for txt in textes:
        with open(os.path.join(export_path, txt), "r", encoding="utf-8") as f:
            textes_contenu.append((txt, f.read()))

    return render_template("whatsapp_stats.html", nom=upload_id, image_urls=images, textes=textes_contenu)
