"""
Point d'entrée WSGI unique (service systemd mon_site) :
  - api.lemarc.fr → mon_api (application Flask séparée)
  - tout le reste → mon_site (lemarc.fr)

En local, http://api.localhost:5000 sert mon_api.
"""

from app import create_app
from mon_api.api_app import start_monitor
from mon_api.api_web import app as mon_api_app

MON_API_HOSTS = {"api.lemarc.fr", "api.localhost"}

site_app = create_app()
start_monitor()


def app(environ, start_response):
    host = environ.get("HTTP_HOST", "").split(":")[0].lower()
    target = mon_api_app if host in MON_API_HOSTS else site_app
    return target(environ, start_response)


if __name__ == "__main__":
    from werkzeug.serving import run_simple

    run_simple("0.0.0.0", 5000, app)
