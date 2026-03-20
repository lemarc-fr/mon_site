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


@main_bp.route("/about")
def about():
    with open("app/static/main/about.md", encoding="utf-8") as f:
        content = markdown.markdown(f.read())
    return render_template("about.html", content=content)


@main_bp.route("/csvision")
def csvision():
    return render_template("csvision.html")


@main_bp.route("/ascii_art")
def asciiart():
    return render_template("ascii_art.html")

@main_bp.route("/Art_Fourrier")
def fourrier():
    return render_template("fourrier.html")