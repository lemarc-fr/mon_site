import atexit
import datetime
import logging
import os
import shutil
import threading
from logging.handlers import RotatingFileHandler

import markdown
from flask import Flask
from flask_login import LoginManager
from markupsafe import Markup

from app.models import db
from app.models.roles import Role
from app.models.user import User


def setup_logger(name, log_file, level=logging.DEBUG, max_bytes=1_000_000, backup_count=3):
    """Crée et retourne un logger."""
    handler = RotatingFileHandler(
        log_file, maxBytes=max_bytes, backupCount=backup_count, encoding="utf-8"
    )
    formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    handler.setFormatter(formatter)

    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.addHandler(handler)
    logger.propagate = False  # Pour éviter que les messages remontent au logger racine
    return logger


def create_app(test_config=None):
    app = Flask(__name__)
    from werkzeug.middleware.proxy_fix import ProxyFix

    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_host=1)

    app.config.from_object("app.config.Config")
    if test_config:
        app.config.update(test_config)
    db.init_app(app)

    with app.app_context():
        db.create_all()

        # --- Initialisation des rôles ---
        role_names = ["user", "stream", "admin"]
        roles = []
        for name in role_names:
            role = Role.query.filter_by(name=name).first()
            if not role:
                role = Role(name=name)
                db.session.add(role)
            roles.append(role)

        # --- Création de l'utilisateur Marc ---
        user = User.query.filter_by(username="Marc").first()
        if not user:
            user = User(username="Marc")
            user.set_password("150718")
            for role in roles:
                user.roles.append(role)
            db.session.add(user)

        db.session.commit()

    login_manager = LoginManager()
    login_manager.login_view = "auth.login"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    @app.template_filter("markdown")
    def markdown_filter(text):
        return Markup(markdown.markdown(text, extensions=["fenced_code", "codehilite"]))

    # Nettoie les handlers hérités
    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)
    if os.path.exists(app.config["LOG_DIR"]):
        shutil.rmtree(app.config["LOG_DIR"])
    os.makedirs(app.config["LOG_DIR"], exist_ok=True)
    app.app_logger = setup_logger("app", os.path.join(app.config["LOG_DIR"], "app.log"))
    app.drive_logger = setup_logger("drive", os.path.join(app.config["LOG_DIR"], "drive.log"))
    app.whatsapp_logger = setup_logger(
        "whatsapp", os.path.join(app.config["LOG_DIR"], "whatsapp.log")
    )
    app.nasa_logger = setup_logger("nasa", os.path.join(app.config["LOG_DIR"], "nasa.log"))
    app.auth_logger = setup_logger("auth", os.path.join(app.config["LOG_DIR"], "auth.log"))

    from app.routes import (
        admin_bp,
        auth_bp,
        base_bp,
        drive_bp,
        external_bp,
        main_bp,
        nasa_bp,
        periodic_fetch,
        whatsapp_bp,
    )

    app.register_blueprint(main_bp)
    app.register_blueprint(drive_bp, url_prefix="/drive")
    app.register_blueprint(external_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(whatsapp_bp, url_prefix="/whatsapp")
    app.register_blueprint(nasa_bp, url_prefix="/nasa")
    app.register_blueprint(base_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")

    # Ne pas démarrer le thread en mode test
    if not app.config.get("TESTING"):
        thread = threading.Thread(target=periodic_fetch, args=(app,), daemon=True)
        thread.start()

    app.app_logger.info(
        f"\n--- Démarrage de l'application à {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---\n\n"
    )

    def log_shutdown():
        app.app_logger.info(
            f"--- Arrêt de l'application à {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---"
        )

    atexit.register(log_shutdown)
    return app
