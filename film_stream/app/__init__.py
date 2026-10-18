import logging
from flask import Flask
from .database import init_db
from .routes import films_bp, admin_bp, pages_bp


def create_app():
    app = Flask(__name__, template_folder="../templates", static_folder="../static")

    app.config.from_pyfile("../config.py", silent=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s – %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        filename=f"{app.config['BASE_DIR']}/log/app.log"
    )

    init_db(app.config["DATABASE"])

    app.register_blueprint(pages_bp)
    app.register_blueprint(films_bp, url_prefix="/api")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")

    return app
