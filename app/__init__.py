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

    # Configure un seul handler global
    log_file = app.config['APP_LOG_FILE']
    log_dir = app.config['APP_LOG_DIR']
    os.makedirs(log_dir, exist_ok=True)

    handler = RotatingFileHandler(log_file, maxBytes=1_000_000, backupCount=3)
    handler.setLevel(logging.INFO)
    handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

    logging.basicConfig(handlers=[handler], level=logging.INFO)

    from app.routes import main_bp, drive_bp, external_bp, admin_bp, blog_bp, resultats_sondage_bp, whatsapp_bp, nasa_bp, periodic_fetch
    app.register_blueprint(main_bp)
    app.register_blueprint(drive_bp)
    app.register_blueprint(external_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(blog_bp)
    #app.register_blueprint(resultats_sondage_bp)
    app.register_blueprint(whatsapp_bp)
    app.register_blueprint(nasa_bp, url_prefix="/nasa")

    thread = threading.Thread(target=periodic_fetch, args=(app,), daemon=True)
    thread.start()

    app.logger.info(f"\n--- Démarrage de l'application à {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---\n\n")
    
    def log_shutdown():
        app.logger.info(f"--- Arrêt de l'application à {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} ---")
    
    atexit.register(log_shutdown)
    return app
