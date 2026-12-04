import atexit
import datetime
import logging
import os
import shutil
from logging.handlers import RotatingFileHandler

import markdown
from flask import Flask, abort, request
from flask_login import LoginManager, current_user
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
        role_names = ["user", "admin"]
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
    # Les workers Gunicorn démarrent en parallèle et font tous ce nettoyage :
    # le dossier peut disparaître sous nos pieds, ce n'est pas une erreur.
    if os.path.exists(app.config["LOG_DIR"]):
        shutil.rmtree(app.config["LOG_DIR"], ignore_errors=True)
    os.makedirs(app.config["LOG_DIR"], exist_ok=True)

    loggers = ["app", "drive", "whatsapp", "nasa", "auth", "film_stream"]
    for logger in loggers:
        setattr(
            app,
            f"{logger}_logger",
            setup_logger(logger, os.path.join(app.config["LOG_DIR"], f"{logger}.log")),
        )

    from app.routes import (
        admin_bp,
        auth_bp,
        base_bp,
        drive_bp,
        external_bp,
        film_stream_bp,
        main_bp,
        maths_bp,
        nasa_bp,
        periodic_fetch,
        plan_de_classe_bp,
        sat_bp,
        whatsapp_bp,
    )

    app.register_blueprint(main_bp)
    app.register_blueprint(maths_bp, url_prefix="/maths")
    app.register_blueprint(drive_bp, url_prefix="/drive")
    app.register_blueprint(external_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(whatsapp_bp, url_prefix="/whatsapp")
    app.register_blueprint(plan_de_classe_bp, url_prefix="/plan_de_classe")
    #app.register_blueprint(film_stream_bp, url_prefix="/stream")
    # app.register_blueprint(nasa_bp, url_prefix="/nasa")
    # app.register_blueprint(sat_bp, url_prefix="/sat")
    app.register_blueprint(base_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")

    # Restreindre l'accès aux routes /admin aux seuls utilisateurs authentifiés ayant le rôle 'admin'
    @app.before_request
    def restrict_admin_blueprint():
        if request.path.startswith("/admin"):
            from flask import (
                current_app,  # import local pour éviter les cycles dans certains contextes
            )

            if current_app.config.get("TESTING"):
                return None
            if not current_user.is_authenticated:
                return login_manager.unauthorized()
            if not current_user.has_role("admin"):
                current_app.auth_logger.warning(
                    f"Accès refusé à /admin pour l'utilisateur {getattr(current_user, 'username', 'inconnu')}"
                )
                return abort(401)

    # Ne pas démarrer les threads en mode test
    if not app.config.get("TESTING"):
        # thread_nasa = threading.Thread(target=periodic_fetch, args=(app,), daemon=True)
        # thread_nasa.start()
        print("no thread")

    app.app_logger.info(
        f"\n--- Démarrage de l'application à {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---\n\n"
    )

    atexit.register(
        lambda: app.app_logger.info(
            f"--- Arrêt de l'application à {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---"
        )
    )

    return app
