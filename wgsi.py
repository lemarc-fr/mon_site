"""
Ancien nom de wsgi.py, encore utilisé par le service systemd mon_site ; lance aussi le
serveur de développement (python wgsi.py).

mon_api (surveillance du réseau + interface web sur api.lemarc.fr) est désactivé :
son code reste dans mon_api/ mais n'est plus chargé ni démarré.
"""

from wsgi import app

if __name__ == "__main__":
    from werkzeug.serving import run_simple

    run_simple("0.0.0.0", 5000, app)
