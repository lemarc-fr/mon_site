import json
import os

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
@main_bp.route("/app")
def sofia():
    return render_template("app.html")

@main_bp.route("/loup")
def loup():
    return render_template("loup.html")

@main_bp.route("/about")
def about():
    with open("app/static/main/about.md", encoding="utf-8") as f:
        content = markdown.markdown(f.read())
    return render_template("about.html", content=content)

'''
@main_bp.route("/csvision")
def csvision():
    return render_template("csvision.html")

'''
@main_bp.route("/ascii_art")
def asciiart():
    return render_template("ascii_art.html")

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
