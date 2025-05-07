import os
import zipfile
from io import BytesIO
import markdown
from flask import Flask, render_template, request, send_file, send_from_directory, redirect

app = Flask(__name__)

BASE_DRIVE = 'drive'
BASE_FICHES = 'fiches'
ABOUT_PATH = 'templates/about.md'
DAMIEN_PATH = '/home/Marc/Developpement/Web/mon_site/Site_web_Damien/'

@app.context_processor
def dynamic_endpoints():
    excluded_routes = {'/drive_download', '/Damien/<path:filename>'}  # Ajoute ici les routes à exclure
    route_names = {
        "/": "Accueil",
        "/about": "À propos",
        "/cours_python/": "Cours Python",
        "/drive": "Drive"
    }
    routes = [
        {"url": rule.rule, "name": route_names.get(rule.rule, rule.rule.strip("/").replace("_", " ").capitalize())}
        for rule in app.url_map.iter_rules()
        if "GET" in rule.methods and not rule.rule.startswith("/static") and rule.rule not in excluded_routes
    ]
    return dict(routes=routes)

@app.template_filter('file_icon_class')
def file_icon_class(filename):
    ext = os.path.splitext(filename)[1].lower()
    return {
        '.txt': 'fa-file-alt',
        '.pdf': 'fa-file-pdf',
        '.doc': 'fa-file-word',
        '.docx': 'fa-file-word',
        '.xls': 'fa-file-excel',
        '.xlsx': 'fa-file-excel',
        '.png': 'fa-file-image',
        '.jpg': 'fa-file-image',
        '.jpeg': 'fa-file-image',
        '.gif': 'fa-file-image',
        '.mp4': 'fa-file-video',
        '.avi': 'fa-file-video',
        '.mkv': 'fa-file-video',
        '.mp3': 'fa-file-audio',
        '.zip': 'fa-file-archive',
        '.rar': 'fa-file-archive',
        '.csv': 'fa-file-csv',
        '.py': 'fa-file-code',
        '.js': 'fa-file-code',
        '.html': 'fa-file-code',
        '.sqlite': 'fa-database',
        '.db': 'fa-database',
    }.get(ext, 'fa-file')



@app.errorhandler(401)
def page_forbidden(e):
    return render_template('401.html'), 401

# Gestionnaire pour l'erreur 404
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.route("/")
def index():
    return render_template("index.html")

@app.route('/about')
def about():
    with open(ABOUT_PATH, 'r', encoding='utf-8') as md_file:
        md_content = md_file.read()
    html_content = markdown.markdown(md_content)
    return render_template('about.html', content=html_content)

@app.route('/cours_python/', methods=['GET'])
def cours_python():
    return render_template('cours_python.html')


@app.route('/drive')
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

@app.route('/drive_download', methods=['GET'])
def drive_download():
    path = request.args.get('path')

    # Interdit les chemins suspects
    if not path or ".." in path or os.path.isabs(path) or not os.path.realpath(path).startswith(os.path.realpath(BASE_DRIVE)):
        return "Chemin interdit", 403

    if not os.path.exists(path):
        return "Fichier ou dossier introuvable", 404

    if os.path.isfile(path):
        return send_file(path, as_attachment=True)
    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for root, dirs, files in os.walk(path):
            for file in files:
                abs_file_path = os.path.join(root, file)
                arcname = os.path.relpath(abs_file_path, start=path)
                zip_file.write(abs_file_path, arcname)
    zip_buffer.seek(0)
    return send_file(zip_buffer, as_attachment=True, download_name=f"{os.path.basename(path)}.zip")
    
@app.route('/Damien')
def damien():
    return redirect('https://damien.tokamac.com')

@app.route('/Scrabble')
def scrable():
    return redirect('https://scrabble.tokamac.com')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)