import os
import time
from datetime import datetime, timedelta

import requests
from flask import Blueprint, current_app, jsonify, render_template

nasa_bp = Blueprint(
    "nasa",
    __name__,
    template_folder="../templates/nasa_image_viewer",
    static_folder="../static/nasa_image_viewer",
)
IMG_DIR = "app/static/nasa_image_viewer/images"
FETCH_INTERVAL = 60 * 30  # 30 minutes


# --- Fonctions utilitaires ---
def _get_api_key():
    return current_app.config.get("NASA_API_KEY", "DEMO_KEY")


def fetch_apod_images(count=3):
    api_key = _get_api_key()
    url = f"https://api.nasa.gov/planetary/apod?api_key={api_key}&count={count}"
    try:
        res = requests.get(url, timeout=10)
        res.raise_for_status()
        data = res.json()
        saved = 0
        for item in data:
            if item.get("media_type") == "image":
                img_url = item["url"]
                filename = os.path.basename(img_url)
                filepath = os.path.join(IMG_DIR, filename)
                if not os.path.exists(filepath):
                    img_data = requests.get(img_url, timeout=10).content
                    with open(filepath, "wb") as f:
                        f.write(img_data)
                    saved += 1
        current_app.nasa_logger.info(f"[APOD] Images sauvegardées : {saved}")
    except Exception as e:
        current_app.nasa_logger.error(f"[APOD] Erreur lors du téléchargement : {e}")


def fetch_earth_images(count=5):
    lat, lon = 48.8566, 2.3522
    today = datetime.now()
    saved = 0

    for i in range(count):
        date = (today - timedelta(days=i * 6)).strftime("%Y-%m-%d")
        filename = f"earth_{date}.png"
        filepath = os.path.join(IMG_DIR, filename)
        if os.path.exists(filepath):
            current_app.nasa_logger.info(f"[Earth] {filename} déjà présent.")
            continue

        url = "https://api.nasa.gov/planetary/earth/imagery"
        params = {
            "lat": lat,
            "lon": lon,
            "date": date,
            "dim": 0.1,
            "api_key": _get_api_key(),
        }

        try:
            res = requests.get(url, params=params, timeout=10, stream=True)
            res.raise_for_status()
            with open(filepath, "wb") as f:
                for chunk in res.iter_content(1024):
                    f.write(chunk)
            current_app.nasa_logger.info(f"[Earth] {filename} téléchargée avec succès.")
            saved += 1
        except Exception as e:
            current_app.nasa_logger.error(f"[Earth] Erreur {filename} : {e}")

    current_app.nasa_logger.info(f"[Earth] Total sauvegardées : {saved}")


def periodic_fetch(app):
    os.makedirs(IMG_DIR, exist_ok=True)
    with app.app_context():
        while True:
            current_app.nasa_logger.info("[Fetch] Lancement récupération NASA...")
            fetch_apod_images(count=3)
            fetch_earth_images(count=5)
            current_app.nasa_logger.info(f"[Fetch] Pause {FETCH_INTERVAL//60} min...")
            time.sleep(FETCH_INTERVAL)


# --- Routes du blueprint ---


@nasa_bp.route("/")
def index():
    images = sorted(
        [img for img in os.listdir(IMG_DIR) if img.lower().endswith((".jpg", ".jpeg", ".png"))]
    )
    return render_template("index_nasa.html", images=images)


@nasa_bp.route("/api/images")
def api_images():
    images = sorted(
        [img for img in os.listdir(IMG_DIR) if img.lower().endswith((".jpg", ".jpeg", ".png"))],
        reverse=False,
    )
    return jsonify(images)
