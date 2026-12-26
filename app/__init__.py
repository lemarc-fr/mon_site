import atexit
import datetime
import logging
import os
import shutil
from logging.handlers import RotatingFileHandler

import markdown
from flask import Flask, abort, current_app, request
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


def configurer_logs(app):
    """Un fichier par logger dans LOG_DIR, ou la sortie standard si LOG_DIR est vide (Vercel)."""
    noms = ["app", "drive", "whatsapp", "nasa", "auth", "film_stream"]
    log_dir = app.config["LOG_DIR"]
    if not log_dir:
        for nom in noms:
            logger = logging.getLogger(nom)
            logger.setLevel(logging.INFO)
            logger.propagate = False
            if not logger.handlers:
                handler = logging.StreamHandler()
                handler.setFormatter(logging.Formatter("%(name)s - %(levelname)s - %(message)s"))
                logger.addHandler(handler)
            setattr(app, f"{nom}_logger", logger)
        return

    # Les workers Gunicorn démarrent en parallèle et font tous ce nettoyage :
    # le dossier peut disparaître sous nos pieds, ce n'est pas une erreur.
    if os.path.exists(log_dir):
        shutil.rmtree(log_dir, ignore_errors=True)
    os.makedirs(log_dir, exist_ok=True)
    for nom in noms:
        setattr(app, f"{nom}_logger", setup_logger(nom, os.path.join(log_dir, f"{nom}.log")))


def init_db():
    """Crée les tables, les rôles et le compte admin s'ils manquent (sans effet sinon)."""
    db.create_all()

    roles = []
    for name in ("user", "admin"):
        role = Role.query.filter_by(name=name).first()
        if not role:
            role = Role(name=name)
            db.session.add(role)
        roles.append(role)

    if not User.query.filter_by(username="Marc").first():
        mot_de_passe = current_app.config.get("ADMIN_PASSWORD")
        if mot_de_passe:
            user = User(username="Marc")
            user.set_password(mot_de_passe)
            for role in roles:
                user.roles.append(role)
            db.session.add(user)
        else:
            print("Compte admin non créé : définir ADMIN_PASSWORD pour le créer.")

    db.session.commit()


def create_app(test_config=None):
    app = Flask(__name__)
    from werkzeug.middleware.proxy_fix import ProxyFix

    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    app.config.from_object("app.config.Config")
    if test_config:
        app.config.update(test_config)
    # Sans base séparée, les films vont dans la base principale
    base_films = app.config["FILM_STREAM_DATABASE"]
    app.config.setdefault("SQLALCHEMY_BINDS", {})["films"] = (
        f"sqlite:///{base_films}" if base_films else app.config["SQLALCHEMY_DATABASE_URI"]
    )
    db.init_app(app)

    if app.config["INIT_DB"]:
        with app.app_context():
            init_db()

    login_manager = LoginManager()
    login_manager.login_view = "auth.login"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.template_filter("markdown")
    def markdown_filter(text):
        return Markup(markdown.markdown(text, extensions=["fenced_code", "codehilite"]))

    # Nettoie les handlers hérités
    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)
    configurer_logs(app)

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
    app.register_blueprint(film_stream_bp, url_prefix="/stream")
    # app.register_blueprint(nasa_bp, url_prefix="/nasa")
    # app.register_blueprint(sat_bp, url_prefix="/sat")
    app.register_blueprint(base_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")

    # Restreindre l'accès aux routes /admin aux seuls utilisateurs authentifiés ayant le rôle 'admin'
    @app.before_request
    def restrict_admin_blueprint():
        if request.path.startswith("/admin"):
            if current_app.config.get("TESTING"):
                return None
            if not current_user.is_authenticated:
                return login_manager.unauthorized()
            if not current_user.has_role("admin"):
                current_app.auth_logger.warning(
                    f"Accès refusé à /admin pour l'utilisateur {getattr(current_user, 'username', 'inconnu')}"
                )
                return abort(401)

    if app.config["CACHE_CDN"]:

        @app.after_request
        def cache_statique(reponse):
            """Fichiers statiques gardés par le CDN de Vercel, qui le vide à chaque déploiement."""
            endpoint = request.endpoint or ""
            if endpoint.split(".")[-1] == "static" and reponse.status_code == 200:
                reponse.headers["Cache-Control"] = "public, max-age=300, s-maxage=31536000"
            return reponse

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
