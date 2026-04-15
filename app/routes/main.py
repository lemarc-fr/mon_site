import json
import os
from functools import lru_cache

import markdown
from flask import Blueprint, render_template

main_bp = Blueprint(
    "main", __name__, template_folder="../templates/main", static_folder="../static/main"
)

# ---------------------------------------------------
# Routes
# ---------------------------------------------------


@main_bp.route("/")
def index():
    return render_template("index.html")


@lru_cache(maxsize=1)
def _load_about_content():
    with open("app/static/main/about.md", encoding="utf-8") as f:
        return markdown.markdown(f.read())


@main_bp.route("/about")
def about():
    return render_template("about.html", content=_load_about_content())


@main_bp.route("/csvision")
def csvision():
    return render_template("csvision.html")


@main_bp.route("/ascii_art")
def asciiart():
    return render_template("ascii_art.html")


@lru_cache(maxsize=1)
def load_fourier_manifest():
    manifest_path = os.path.join(main_bp.static_folder, 'webpack/manifest.json')
    with open(manifest_path) as f:
        return json.load(f)


@main_bp.route("/Art_Fourier")
def fourier():
    return render_template(
        'fourier.html',
        manifest_fourier=load_fourier_manifest()
    )