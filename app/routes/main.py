from flask import Blueprint, render_template
import markdown

main_bp = Blueprint('main', __name__)


@main_bp.route("/")
def index():
    return render_template('index.html')

@main_bp.route('/about')
def about():
    with open("app/templates/about.md", "r", encoding='utf-8') as f:
        content = markdown.markdown(f.read())
    return render_template("about.html", content=content)

@main_bp.route('/cours_python/')
def cours():
    return render_template("cours_python.html")
