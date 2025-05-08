from flask import Flask

def create_app():
    app = Flask(__name__)

    # Config optionnelle
    app.config.from_object("app.config.Config")

    # Enregistrement des Blueprints
    from app.routes import main_bp, drive_bp, external_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(drive_bp)
    app.register_blueprint(external_bp)

    return app
