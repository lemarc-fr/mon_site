import os
from functools import lru_cache

from flask import Blueprint, render_template

base_bp = Blueprint(
    "base", __name__, template_folder="../templates/base", static_folder="../static/base"
)


@lru_cache(maxsize=1)
def _build_routes(app):
    exclude = {
        "/static/<path:filename>",
        "/favicon.ico",
        "/robots.txt",
        "/sitemap.xml",
        "/ads.txt",
    }
    routes = []
    for rule in app.url_map.iter_rules():
        url = rule.rule
        if (
            url in exclude
            or "<" in url  # pas de paramètres dynamiques
            or rule.endpoint.startswith("static")
        ):
            continue
        parts = [p for p in url.strip("/").split("/") if p]
        if len(parts) > 1:
            continue
        name = url.strip("/") or "Accueil"
        name = name.replace("_", " ").capitalize()
        routes.append({"url": url, "name": name})
    return routes


@base_bp.app_context_processor
def dynamic_endpoints():
    from flask import current_app

    return dict(routes=_build_routes(current_app._get_current_object()))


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
