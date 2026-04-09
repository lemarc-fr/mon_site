import os

try:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
except NameError:
    BASE_DIR = os.path.abspath(os.getcwd())

# Chemin vers la base SQLite
DATABASE = os.path.join(BASE_DIR, "films.db")

# Dossier des vidéos encodées servies par Nginx
VIDEO_DIR = os.path.join(BASE_DIR, "video")

# Dossier d'archivage des sources originales
ARCHIVE_DIR = os.path.expanduser("~/Film")

# Script de conversion
CHANGE_FILM_SCRIPT = os.path.join(BASE_DIR, "change_film.sh")

# Token admin (à changer !)
ADMIN_TOKEN = "changeme_token_secret"

# Nombre max de films simultanés
MAX_FILMS = 10
