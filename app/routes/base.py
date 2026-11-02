import os

from flask import Blueprint, render_template

base_bp = Blueprint(
    "base", __name__, template_folder="../templates/base", static_folder="../static/base"
)


# Barre de navigation : (endpoint, libellé), dans l'ordre d'affichage.
# Les pages absentes (politiques de confidentialité /app et /loup, anciennes URL…)
# restent accessibles par leur lien direct mais n'apparaissent pas ici.
NAVIGATION = [
    ("maths.index", "Maths"),
    ("whatsapp.whatsapp_form", "WhatsApp"),
    ("plan_de_classe.index", "Plan de classe"),
    ("main.asciiart", "ASCII"),
    ("drive.drive", "Drive"),
    ("film_stream.index", "Stream"),
    ("external.cours_python", "Cours Python"),
    ("external.damien", "Damien"),
    ("main.about", "À propos"),
]
NAVIGATION_ADMIN = [("admin.dashboard", "Admin")]


@base_bp.app_context_processor
def dynamic_endpoints():
    from flask import current_app, request, url_for
    from flask_login import current_user

    entrees = list(NAVIGATION)
    if current_user.is_authenticated and current_user.has_role("admin"):
        entrees += NAVIGATION_ADMIN

    routes = []
    for endpoint, nom in entrees:
        if endpoint not in current_app.view_functions:
            continue
        url = url_for(endpoint)
        sous_page = url != "/" and request.path.startswith(url.rstrip("/") + "/")
        actif = request.path == url or sous_page
        routes.append({"url": url, "name": nom, "actif": actif})
    return dict(routes=routes)


@base_bp.app_template_filter("file_icon_class")
def file_icon_class(filename):
    ext = os.path.splitext(filename)[1].lower()
    return {
        ".txt": "fa-file-alt",
        ".pdf": "fa-file-pdf",
        ".doc": "fa-file-word",
        ".docx": "fa-file-word",
        ".xls": "fa-file-excel",
        ".xlsx": "fa-file-excel",
        ".png": "fa-file-image",
        ".jpg": "fa-file-image",
        ".jpeg": "fa-file-image",
        ".gif": "fa-file-image",
        ".mp4": "fa-file-video",
        ".avi": "fa-file-video",
        ".mkv": "fa-file-video",
        ".mp3": "fa-file-audio",
        ".zip": "fa-file-archive",
        ".rar": "fa-file-archive",
        ".csv": "fa-file-csv",
        ".py": "fa-file-code",
        ".js": "fa-file-code",
        ".cpp": "fa-file-code",
        ".html": "fa-file-code",
        ".sqlite": "fa-database",
        ".db": "fa-database",
    }.get(ext, "fa-file")


@base_bp.app_errorhandler(401)
def page_forbidden(e):
    return render_template("401.html"), 401


@base_bp.app_errorhandler(404)
def page_not_found(e):
    return render_template("404.html"), 404
