"""Point d'entrée WSGI : lemarc.fr, sur Vercel comme avec Gunicorn."""

from app import create_app

app = create_app()
