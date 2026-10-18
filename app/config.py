import os

basedir = os.path.abspath(os.path.dirname(__file__))
os.makedirs(os.path.join(os.path.dirname(__file__), "instance"), exist_ok=True)


class Config:
    DEBUG = False
    SECRET_KEY = "secret-key"
    NASA_API_KEY = "hLOnJacEmtT5XDcFpPsffWa8hoAir2BJqjHrUToC"
    JWST_API = "fcd15383-0b5c-4603-bae0-3846be53fc23"
    LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(basedir, "instance", "app.db")
    SESSION_COOKIE_SAMESITE = "Lax"
    GOOGLE_CLIENT_ID = "7529833414-fdds42568iqfro2ajef9vekoagn3k7ou.apps.googleusercontent.com"
    GOOGLE_CLIENT_SECRET = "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"
    # Liste des satellites à suivre (NORAD CATNR). Ajoutez des IDs ici pour étendre le suivi.
    SAT_TRACKER_NORAD_IDS = [25544, 20580]  # ISS, HST

    # film_stream (/stream)
    FILM_STREAM_DATABASE = os.path.join(basedir, "instance", "films.db")
    # Vidéos encodées, servies directement par Nginx en production
    FILM_STREAM_VIDEO_DIR = os.path.join(basedir, "static", "film_stream", "video")
    # Archivage des sources originales
    FILM_STREAM_ARCHIVE_DIR = os.path.expanduser("~/Film")
    FILM_STREAM_SCRIPT = os.path.join(os.path.dirname(basedir), "bin", "change_film.sh")
    FILM_STREAM_ADMIN_TOKEN = "changeme_token_secret"  # à changer !
    FILM_STREAM_MAX_FILMS = 10
