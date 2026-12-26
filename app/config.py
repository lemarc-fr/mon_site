import os
import secrets

from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
racine = os.path.dirname(basedir)
instance = os.path.join(basedir, "instance")

# Secrets et réglages locaux (fichier ignoré par git) ; sur Vercel, ce sont les
# variables d'environnement du projet.
load_dotenv(os.path.join(racine, ".env"))

# Sur Vercel, le disque est en lecture seule (sauf /tmp, temporaire) : rien n'y est écrit.
SUR_VERCEL = bool(os.environ.get("VERCEL"))

if not SUR_VERCEL:
    os.makedirs(instance, exist_ok=True)


def _cle_secrete():
    """SECRET_KEY de l'environnement, sinon une clé aléatoire gardée dans instance/."""
    cle = os.environ.get("SECRET_KEY")
    if cle:
        return cle
    if SUR_VERCEL:
        print("ATTENTION : SECRET_KEY absente, les sessions ne survivront pas à l'instance.")
        return secrets.token_hex(32)
    chemin = os.path.join(instance, "secret_key")
    try:
        # « x » : un seul worker Gunicorn crée le fichier, les autres le relisent
        with open(chemin, "x", encoding="utf-8") as f:
            f.write(secrets.token_hex(32))
    except FileExistsError:
        pass
    with open(chemin, encoding="utf-8") as f:
        return f.read().strip()


def _uri_postgres(uri):
    """postgres://… ou postgresql://… → pilote psycopg 3."""
    for prefixe in ("postgres://", "postgresql://"):
        if uri.startswith(prefixe):
            return "postgresql+psycopg://" + uri[len(prefixe) :]
    return uri


def _uri_base():
    uri = os.environ.get("DATABASE_URL")
    if uri:
        return _uri_postgres(uri)
    if SUR_VERCEL:
        raise RuntimeError("DATABASE_URL est obligatoire sur Vercel (base Neon).")
    return "sqlite:///" + os.path.join(instance, "app.db")


class Config:
    DEBUG = False
    SECRET_KEY = _cle_secrete()
    NASA_API_KEY = os.environ.get("NASA_API_KEY", "DEMO_KEY")
    JWST_API = os.environ.get("JWST_API", "")
    # None : journaux sur la sortie standard, lisibles dans l'onglet Logs de Vercel
    LOG_DIR = None if SUR_VERCEL else os.path.join(racine, "logs")

    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_DATABASE_URI = _uri_base()
    # Neon coupe les connexions inactives : on les vérifie avant de s'en servir
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 280}
    if SQLALCHEMY_DATABASE_URI.startswith("postgresql"):
        # L'adresse Neon passe par un répartiteur (PgBouncer) : pas de requêtes préparées
        SQLALCHEMY_ENGINE_OPTIONS["connect_args"] = {"prepare_threshold": None}
    # Tables et rôles créés au démarrage ; sur Vercel, c'est fait une fois par le build
    INIT_DB = not SUR_VERCEL
    # Mot de passe du compte admin « Marc », utilisé seulement si le compte n'existe pas
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")

    CACHE_CDN = SUR_VERCEL
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = SUR_VERCEL
    GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "")
    GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "")
    # Liste des satellites à suivre (NORAD CATNR). Ajoutez des IDs ici pour étendre le suivi.
    SAT_TRACKER_NORAD_IDS = [25544, 20580]  # ISS, HST

    # Cloudflare R2 : fichiers du drive (drive/…) et films (films/…).
    # Sans ces variables, le site utilise le disque local.
    R2_ENDPOINT = os.environ.get("R2_ENDPOINT")  # https://<compte>.r2.cloudflarestorage.com
    R2_BUCKET = os.environ.get("R2_BUCKET")
    R2_ACCESS_KEY_ID = os.environ.get("R2_ACCESS_KEY_ID")
    R2_SECRET_ACCESS_KEY = os.environ.get("R2_SECRET_ACCESS_KEY")
    # Envois refusés au-delà : l'offre gratuite s'arrête à 10 Go, et R2 n'a pas de plafond
    R2_QUOTA_GO = float(os.environ.get("R2_QUOTA_GO", "9"))

    # film_stream (/stream)
    # Base séparée en local (films.db) ; dans la base principale dès que DATABASE_URL est défini
    FILM_STREAM_DATABASE = (
        None if os.environ.get("DATABASE_URL") else os.path.join(instance, "films.db")
    )
    # Vidéos encodées, servies directement par Nginx (sans R2)
    FILM_STREAM_VIDEO_DIR = os.path.join(basedir, "static", "film_stream", "video")
    # Archivage des sources originales
    FILM_STREAM_ARCHIVE_DIR = os.path.expanduser("~/Film")
    FILM_STREAM_SCRIPT = os.path.join(racine, "bin", "change_film.sh")
    # Vide : l'administration de Stream est fermée
    FILM_STREAM_ADMIN_TOKEN = os.environ.get("FILM_STREAM_ADMIN_TOKEN", "")
    FILM_STREAM_MAX_FILMS = 10
