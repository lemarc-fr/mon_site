from flask import Blueprint, render_template
import markdown

main_bp = Blueprint('main', __name__,
                    template_folder="../templates/main",
                    static_folder="../static/main"
                    )


@main_bp.route("/")
def index():
    return render_template('index.html')

@main_bp.route('/about')
def about():
    with open("app/static/main/about.md", "r", encoding='utf-8') as f:
        content = markdown.markdown(f.read())
    return render_template("about.html", content=content)

