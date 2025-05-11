from flask import Blueprint, request, render_template, send_file
import os, zipfile
from io import BytesIO

drive_bp = Blueprint('drive', __name__, root_path="/home/Marc/Developppement/Web/mon_site/drive")

BASE_DRIVE = 'drive'

@drive_bp.route('/drive')
def drive():
    current_path = request.args.get('path', BASE_DRIVE)

    # Interdit les chemins absolus ou avec ".."
    if ".." in current_path or os.path.isabs(current_path):
        return "Chemin interdit", 403

    # Sécurise contre les accès hors du dossier BASE_DRIVE
    if not os.path.commonpath([os.path.realpath(current_path), os.path.realpath(BASE_DRIVE)]) == os.path.realpath(BASE_DRIVE):
        current_path = BASE_DRIVE
    
    try:
        if not os.path.isdir(current_path):
            raise NotADirectoryError(f"{current_path} n'est pas un répertoire")
        entries = os.listdir(current_path)
        items = [
            {
                'name': entry,
                'is_dir': os.path.isdir(os.path.join(current_path, entry)),
                'path': os.path.join(current_path, entry)
            } for entry in entries
        ]
        items.sort(key=lambda x: (not x['is_dir'], x['name'].lower()))
    except (FileNotFoundError, NotADirectoryError) as e:
        items = []
    return render_template('drive.html', items=items)

@drive_bp.route('/drive_download', methods=['GET'])
def drive_download():
    path = request.args.get('path')

    # Interdit les chemins suspects
    if not path or ".." in path or os.path.isabs(path):
        return "Chemin interdit", 403

    # 🔧 On reconstruit un chemin absolu sécurisé
    abs_path = os.path.realpath(os.path.join(BASE_DRIVE, os.path.relpath(path, BASE_DRIVE)))

    # Vérifie que c'est bien dans le drive
    if not abs_path.startswith(os.path.realpath(BASE_DRIVE)):
        return "Chemin interdit", 403

    if not os.path.exists(abs_path):
        return "Fichier ou dossier introuvable", 404

    if os.path.isfile(abs_path):
        return send_file(abs_path, as_attachment=True)

    # Sinon, on zippe le dossier
    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for root, dirs, files in os.walk(abs_path):
            for file in files:
                abs_file_path = os.path.join(root, file)
                arcname = os.path.relpath(abs_file_path, start=abs_path)
                zip_file.write(abs_file_path, arcname)
    zip_buffer.seek(0)
    return send_file(zip_buffer, as_attachment=True, download_name=f"{os.path.basename(abs_path)}.zip")

@drive_bp.route('/drive_download_bulk', methods=['POST'])
def drive_download_bulk():
    selected_paths = request.form.getlist('selected_paths')
    base_path = request.form.get('base_path', BASE_DRIVE)

    if not selected_paths:
        return "Aucun fichier sélectionné", 400

    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for rel_path in selected_paths:
            safe_path = os.path.realpath(os.path.join(BASE_DRIVE, os.path.relpath(rel_path, BASE_DRIVE)))

            # Vérification sécurité
            if not safe_path.startswith(os.path.realpath(BASE_DRIVE)):
                continue  # Skip les chemins douteux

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
    return send_file(zip_buffer, as_attachment=True, download_name="selection.zip")
