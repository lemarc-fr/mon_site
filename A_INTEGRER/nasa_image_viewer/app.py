import os
import threading
import time
import requests
from flask import Flask, render_template
from datetime import datetime, timedelta

NASA_API_KEY = app.config['NASA_API_KEY']
IMG_DIR = "static/images"
FETCH_INTERVAL = 60 * 30  # toutes les 30 minutes

app = Flask(__name__)
os.makedirs(IMG_DIR, exist_ok=True)

@app.context_processor
def inject_routes():
    return dict(routes=[
        {"name": "Accueil", "url": "/"},
        # Ajoute d'autres routes ici si tu veux
    ])

def fetch_apod_images(count=3):
    """
    Récupère count images APOD et les sauvegarde dans IMG_DIR si nouvelles.
    """
    url = f"https://api.nasa.gov/planetary/apod?api_key={NASA_API_KEY}&count={count}"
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
        print(f"[APOD] Images sauvegardées : {saved}")
    except Exception as e:
        print(f"[APOD] Erreur lors du téléchargement : {e}")

def fetch_earth_images(count=5):
    """
    Récupère `count` images satellite de la Terre (Paris) à différentes dates,
    et les sauvegarde si elles n'existent pas encore.
    """
    lat, lon = 48.8566, 2.3522
    today = datetime.now()
    saved = 0

    for i in range(count):
        # Espacer les dates de 6 jours vers le passé par exemple
        date = (today - timedelta(days=i*6)).strftime('%Y-%m-%d')
        filename = f"earth_{date}.png"
        filepath = os.path.join(IMG_DIR, filename)
        if os.path.exists(filepath):
            print(f"[Earth] Image {filename} déjà présente, pas de téléchargement.")
            continue

        url = "https://api.nasa.gov/planetary/earth/imagery"
        params = {
            "lat": lat,
            "lon": lon,
            "date": date,
            "dim": 0.1,
            "api_key": NASA_API_KEY
        }

        try:
            res = requests.get(url, params=params, timeout=10, stream=True)
            res.raise_for_status()
            with open(filepath, "wb") as f:
                for chunk in res.iter_content(1024):
                    f.write(chunk)
            print(f"[Earth] Image {filename} téléchargée avec succès.")
            saved += 1
        except Exception as e:
            print(f"[Earth] Erreur lors du téléchargement de {filename} : {e}")

    print(f"[Earth] Total images sauvegardées : {saved}")


def periodic_fetch():
    while True:
        print("[Fetch] Démarrage de la récupération des images NASA...")
        fetch_apod_images(count=3)
        fetch_earth_images(count=5)
        print(f"[Fetch] Attente {FETCH_INTERVAL//60} minutes avant prochaine récupération...")
        time.sleep(FETCH_INTERVAL)


@app.route('/')
def index():
    images = sorted([
        img for img in os.listdir(IMG_DIR) 
        if img.lower().endswith((".jpg", ".jpeg", ".png"))
    ])
    return render_template("index.html", images=images)

from flask import jsonify

@app.route("/api/images")
def api_images():
    images = sorted([
        img for img in os.listdir(IMG_DIR)
        if img.lower().endswith((".jpg", ".jpeg", ".png"))
    ], reverse=False)
    return jsonify(images)

if __name__ == "__main__":
    thread = threading.Thread(target=periodic_fetch, daemon=True)
    thread.start()
    app.run(debug=True, port=5004)
