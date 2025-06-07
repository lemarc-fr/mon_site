from flask import Blueprint, render_template, request, redirect, url_for, send_from_directory
import os
import zipfile
import sqlite3
from datetime import datetime
from app.utils.stats_final import analyser_chat_whatsapp

"""
TODO :
Securiser reception zip
enlever limite taille de fichier
prendre en compte export apple
"""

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

    # Étape 1 : enregistrer en base pour récupérer l'ID
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""CREATE TABLE IF NOT EXISTS whatsapp_uploads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                author TEXT,
                start_date TEXT,
                password TEXT,
                chat_name TEXT,
                chat_os TEXT,
                cur_date TEXT                
                )""")

    cur.execute("INSERT INTO whatsapp_uploads (author, start_date, password, chat_name, chat_os, cur_date) VALUES (?, ?, ?, ?, ?, ?)",
            (author, start_date, password, chat_name, chat_os, cur_date))
    conn.commit()
    upload_id = cur.lastrowid
    conn.close()

    # Étape 2 : enregistrer le fichier zip dans /whatsapp_export/<id>
    export_path = os.path.join(EXPORT_DIR, str(upload_id))
    os.makedirs(export_path, exist_ok=True)

    zip_path = os.path.join(export_path, "discussion.zip")
    zipfile_obj.save(zip_path)

    if not zipfile_obj.filename.lower().endswith(".zip"):
        return render_template("whatsapp.html", error="Le fichier doit être une archive .zip.")

    def is_safe_path(base_path, target):
        return os.path.realpath(target).startswith(os.path.realpath(base_path))

    with zipfile.ZipFile(zip_path, "r") as zip_ref:
        for member in zip_ref.namelist():
            member_path = os.path.join(export_path, member)
            if not is_safe_path(export_path, member_path):
                return render_template("whatsapp.html", error="Archive ZIP invalide ou potentiellement dangereuse.")
        zip_ref.extractall(export_path)

    # Étape 4 : détecter le fichier .txt
    txt_file = next((f for f in os.listdir(export_path) if f.lower().endswith(".txt")), None)
    if not txt_file:
        return render_template("whatsapp.html", error="Aucun fichier .txt trouvé dans le zip.")

    txt_path = os.path.join(export_path, txt_file)

    # Étape 5 : lancer l’analyse
    output_dir = os.path.join(export_path, "sortie")
    os.makedirs(output_dir, exist_ok=True)

    analyser_chat_whatsapp(txt_path, start_date, output_dir)

    return redirect(url_for("whatsapp.stats", upload_id=upload_id))



@whatsapp_bp.route("/whatsapp/stats/<int:upload_id>", methods=["GET", "POST"])
def stats(upload_id):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT password, author, chat_name FROM whatsapp_uploads WHERE id = ?", (upload_id,))
    row = cur.fetchone()
    conn.close()

    if not row:
        return "Projet introuvable", 404

    correct_password, author, chat_name = row
    project_name_template = f"{author} ({chat_name})"

    if request.method == "POST":
        user_password = request.form.get("password")
        if (user_password != correct_password) or not user_password :
            return render_template("whatsapp_password.html", project_name=project_name_template, error="Mot de passe incorrect.")
    else:
        # Affiche formulaire si méthode GET
        return render_template("whatsapp_password.html", project_name=project_name_template)

    # Si le mot de passe est correct → charger les stats
    export_path = os.path.join(EXPORT_DIR, str(upload_id), "sortie")
    if not os.path.exists(export_path):
        return f"Aucune sortie trouvée pour l’upload ID {upload_id}", 404

    images = [f for f in os.listdir(export_path) if f.lower().endswith((".png", ".jpg"))]
    textes = [f for f in os.listdir(export_path) if f.lower().endswith(".txt")]

    textes_contenu = []
    for txt in textes:
        with open(os.path.join(export_path, txt), "r", encoding="utf-8") as f:
            textes_contenu.append((txt, f.read()))

    return render_template("whatsapp_stats.html", upload_id=upload_id, project_name=project_name_template, image_urls=images, textes=textes_contenu)
