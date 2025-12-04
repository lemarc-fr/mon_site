from flask import Blueprint, render_template
import subprocess
import requests
import markdown

main_bp = Blueprint(
    'main',
    __name__,
    template_folder="../templates/main",
    static_folder="../static/main"
)

# ---------------------------------------------------
# Utils Git
# ---------------------------------------------------

def get_last_commit(path="."):
    out = subprocess.check_output(
        ["git", "-C", path, "log", "-1",
         "--pretty=format:%h|%ad|%s", "--date=short"],
        text=True
    )
    sha, date, msg = out.split("|")
    return {"sha": sha, "date": date, "message": msg}

def get_submodule_last_commit():
    return get_last_commit("app/static/drive/drive")

# ---------------------------------------------------
# Routes
# ---------------------------------------------------

@main_bp.route("/")
def index():
    last_commit = get_last_commit()
    last_drive_commit = get_submodule_last_commit()
    return render_template(
        "index.html",
        last_commit=last_commit,
        last_drive_commit=last_drive_commit,
    )


@main_bp.route('/about')
def about():
    with open("app/static/main/about.md", "r", encoding='utf-8') as f:
        content = markdown.markdown(f.read())
    return render_template("about.html", content=content)
