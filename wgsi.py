"""
Point d'entrée WSGI unique (service systemd mon_site) : lemarc.fr.

mon_api (surveillance du réseau + interface web sur api.lemarc.fr) est désactivé :
son code reste dans mon_api/ mais n'est plus chargé ni démarré.
"""

from app import create_app

app = create_app()


if __name__ == "__main__":
    from werkzeug.serving import run_simple

    run_simple("0.0.0.0", 5000, app)
