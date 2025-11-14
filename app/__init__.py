from flask import Flask
import logging
from logging.handlers import RotatingFileHandler
import os
import datetime
import atexit
import markdown
import threading
from markupsafe import Markup
from app.utils.models import db

def setup_logger(name, log_file, level=logging.INFO, max_bytes=1_000_000, backup_count=3):
    """Crée et retourne un logger."""
    os.makedirs(os.path.dirname(log_file), exist_ok=True)

    handler = RotatingFileHandler(log_file, maxBytes=max_bytes, backupCount=backup_count)
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    handler.setFormatter(formatter)

    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.addHandler(handler)
    logger.propagate = False  # Pour éviter que les messages remontent au logger racine
    return logger

def create_app():
    app = Flask(__name__)
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_host=1)
    
    app.config.from_object("app.config.Config")
    db.init_app(app)

    with app.app_context():
        db.create_all()

    @app.template_filter('markdown')
    def markdown_filter(text):
        return Markup(markdown.markdown(text, extensions=['fenced_code', 'codehilite']))

    # Nettoie les handlers hérités
    for handler in logging.root.handlers[:]:
        logging.root.removeHandler(handler)

    # Loggers séparés
    app.app_logger = setup_logger('app', os.path.join(app.config['LOG_DIR'], 'app.log'))
    app.drive_logger = setup_logger('drive', os.path.join(app.config['LOG_DIR'], 'drive.log'))
    app.whatsapp_logger = setup_logger('whatsapp', os.path.join(app.config['LOG_DIR'], 'whatsapp.log'))
    app.nasa_logger = setup_logger('nasa', os.path.join(app.config['LOG_DIR'], 'nasa.log'))

    from app.routes import main_bp, drive_bp, external_bp, admin_bp, blog_bp, resultats_sondage_bp, whatsapp_bp, nasa_bp, periodic_fetch, base_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(drive_bp, url_prefix="/drive")
    app.register_blueprint(external_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(blog_bp, url_prefix="/blog")
    app.register_blueprint(whatsapp_bp, url_prefix="/whatsapp")
    app.register_blueprint(nasa_bp, url_prefix="/nasa")
    #app.register_blueprint(resultats_sondage_bp)
    app.register_blueprint(base_bp)
    thread = threading.Thread(target=periodic_fetch, args=(app,), daemon=True)
    thread.start()

    app.app_logger.info(f"\n--- Démarrage de l'application à {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---\n\n")
    
    def log_shutdown():
        app.app_logger.info(f"--- Arrêt de l'application à {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---")
    
    atexit.register(log_shutdown)
    return app
