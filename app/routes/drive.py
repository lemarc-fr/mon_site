from flask import Blueprint, request, render_template, send_file, current_app
import os, zipfile
from io import BytesIO

drive_bp = Blueprint('drive', __name__, root_path="/home/Marc/Developppement/Web/mon_site/drive")

BASE_DRIVE = 'drive'

@drive_bp.route('/')
def drive():
    current_path = request.args.get('path', BASE_DRIVE)

    # Interdit les chemins absolus ou avec ".."
    if ".." in current_path or os.path.isabs(current_path):
        current_app.drive_logger.warning(f"Tentative d'accès interdit à {current_path} depuis {request.remote_addr}")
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
                'path': os.path.join(current_path, entry).replace("\\", "/")
            } for entry in entries
        ]
        items.sort(key=lambda x: (not x['is_dir'], x['name'].lower()))
        current_app.drive_logger.info(f"[{request.remote_addr}] Accès dossier: {current_path}")
    except (FileNotFoundError, NotADirectoryError) as e:
        items = []
        current_app.drive_logger.error(f"[{request.remote_addr}] Erreur accès {current_path} : {e}")

    return render_template('drive.html', items=items)

@drive_bp.route('/drive_download', methods=['GET'])
def drive_download():
    path = request.args.get('path')

    # Interdit les chemins suspects
    if not path or ".." in path or os.path.isabs(path):
        current_app.drive_logger.warning(f"Téléchargement interdit: {path} depuis {request.remote_addr}")
        return "Chemin interdit", 403

    # 🔧 On reconstruit un chemin absolu sécurisé
    abs_path = os.path.realpath(os.path.join(BASE_DRIVE, os.path.relpath(path, BASE_DRIVE)))

    # Vérifie que c'est bien dans le drive
    if not abs_path.startswith(os.path.realpath(BASE_DRIVE)):
        current_app.drive_logger.warning(f"Téléchargement bloqué: {abs_path} depuis {request.remote_addr}")
        return "Chemin interdit", 403

    if not os.path.exists(abs_path):
        current_app.drive_logger.warning(f"Téléchargement introuvable: {abs_path} depuis {request.remote_addr}")
        return "Fichier ou dossier introuvable", 404
    
    current_app.drive_logger.info(f"[{request.remote_addr}] Téléchargement : {abs_path}")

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
    current_app.drive_logger.info(f"[{request.remote_addr}] Téléchargement : {len(selected_paths)} fichiers sélectionnés depuis {base_path}")

    return send_file(zip_buffer, as_attachment=True, download_name="selection.zip")

@drive_bp.route('/drive_preview')
def drive_preview():
    path = request.args.get('path')

    # sécurité : reconstruire chemin absolu
    abs_path = os.path.realpath(os.path.join(BASE_DRIVE, os.path.relpath(path, BASE_DRIVE)))

    if not abs_path.startswith(os.path.realpath(BASE_DRIVE)) or not os.path.exists(abs_path):
        return "Chemin interdit", 403

    ext = os.path.splitext(abs_path)[1].lower()

    if ext in ['.jpg', '.jpeg', '.png', '.gif', '.pdf']:
        return send_file(abs_path)
    elif ext in ['.txt', '.md', '.csv', '.html', '.js', '.py', '.cpp', '.h', '.c']:
        with open(abs_path, 'r', encoding='utf-8', errors='ignore') as f:
            return f.read()
    else:
        return "Type non supporté", 415
