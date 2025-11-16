from flask import Blueprint, render_template, url_for
import os

resultats_sondage_bp = Blueprint('resultats_sondage', __name__,
                                template_folder="../templates/resultats_sondage",
                                static_folder="../static/resultats_sondage"
                                )

@resultats_sondage_bp.route('/resultats_sondage')
def show_resultats_sondage():
    image_folder = "static/resultats_sondage"
    # Liste tous les fichiers dans le dossier, filtre les .png
    images = [f for f in os.listdir(os.path.join("app", image_folder)) if f.endswith(".png")]
    images.sort()  # optionnel : trier les images
    image_urls = [url_for('static', filename=f"{img}") for img in images]
    return render_template("resultats_sondage.html", image_urls=image_urls)