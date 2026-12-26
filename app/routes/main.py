import json
import os
import subprocess

import markdown
from flask import Blueprint, current_app, redirect, render_template, url_for

main_bp = Blueprint(
    "main", __name__, template_folder="../templates/main", static_folder="../static/main"
)

# Sommaire de la page d'accueil : (endpoint, titre, description)
OUTILS = [
    ("maths.index", "Maths", "Équations différentielles, épicycles de Fourier."),
    (
        "whatsapp.whatsapp_form",
        "Statistiques WhatsApp",
        "Qui parle le plus, quand et de quoi, à partir de l'export d'une discussion.",
    ),
    ("plan_de_classe.index", "Plan de classe", "Placer une classe en respectant des contraintes."),
    ("main.asciiart", "ASCII", "Transformer une image en art ASCII."),
    (
        "main.rubiks_4x4",
        "Rubik's cube 4x4",
        "Résoudre le 4x4 en quatre étapes, avec les formules animées.",
    ),
    ("drive.drive", "Drive", "Fichiers partagés : cours, TP, documents."),
    ("film_stream.index", "Stream", "Films à regarder en ligne."),
]
AILLEURS = [
    ("external.cours_python", "Cours Python", "Le cours de Python, sur un autre site."),
    ("external.damien", "Damien", "Le site de Damien."),
]


# ---------------------------------------------------
# Utils Git
# ---------------------------------------------------


def get_last_commit(path="."):
    """Dernier commit d'un dépôt, ou None si git est indisponible."""
    try:
        out = subprocess.check_output(
            ["git", "-C", path, "log", "-1", "--pretty=format:%h|%ad|%s", "--date=short"],
            text=True,
        )
        sha, date, msg = out.split("|", 2)
    except (OSError, ValueError, subprocess.CalledProcessError):
        return None
    return {"sha": sha, "date": date, "message": msg}


def derniers_commits():
    """(site, drive). Sur Vercel, sans dépôt git, le build les note dans build_info.json."""
    chemin = os.path.join(current_app.root_path, "build_info.json")
    if os.path.exists(chemin):
        with open(chemin, encoding="utf-8") as f:
            infos = json.load(f)
        return infos.get("site"), infos.get("drive")
    return get_last_commit(), get_last_commit("app/static/drive/drive")


# ---------------------------------------------------
# Routes
# ---------------------------------------------------


def _actifs(entrees):
    """Ne garde que les entrées dont le blueprint est enregistré (évite un BuildError)."""
    return [e for e in entrees if e[0] in current_app.view_functions]


@main_bp.route("/")
def index():
    last_commit, last_drive_commit = derniers_commits()
    return render_template(
        "index.html",
        outils=_actifs(OUTILS),
        ailleurs=_actifs(AILLEURS),
        last_commit=last_commit,
        last_drive_commit=last_drive_commit,
    )


# Politiques de confidentialité des applications (liens donnés aux stores,
# volontairement absents de la navigation)
@main_bp.route("/app")
def sofia():
    return render_template("app.html")


@main_bp.route("/loup")
def loup():
    return render_template("loup.html")


@main_bp.route("/about")
def about():
    chemin = os.path.join(current_app.static_folder, "main", "about.md")
    with open(chemin, encoding="utf-8") as f:
        content = markdown.markdown(f.read())
    return render_template("about.html", content=content)


@main_bp.route("/ascii_art")
def asciiart():
    return render_template("ascii_art.html")


@main_bp.route("/rubiks-4x4")
def rubiks_4x4():
    return render_template("rubiks_4x4.html")


@main_bp.route("/Art_Fourier")
def fourier():
    return redirect(url_for("maths.fourier"), code=301)
