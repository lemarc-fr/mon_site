import os
import re
import secrets
import tempfile
import zipfile
from datetime import datetime

from flask import (
    Blueprint,
    Response,
    abort,
    current_app,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user

from app.models.whatsapp_model import WhatsappFichier, WhatsappUpload, db

whatsapp_bp = Blueprint(
    "whatsapp",
    __name__,
    template_folder="../templates/whatsapp",
    static_folder="../static/whatsapp",
)

TAILLE_MAX_TXT = 100 * 1024 * 1024  # texte décompressé (protège des « bombes » zip)

# Date utilisée quand aucune date de début n'est donnée : toute la discussion est analysée
DEBUT_PAR_DEFAUT = datetime(1970, 1, 1)

LEGENDES_IMAGES = {
    "image_0.png": "Activité par jour",
    "image_1.png": "Mots les plus utilisés",
    "image_2.png": "Activité par heure et jour de la semaine",
    "image_3.png": "Textes et médias",
    "image_4.png": "Participants les plus actifs",
}

# Ligne de statistiques.txt → libellé affiché dans le résumé
RESUME = {
    "Total messages": "Messages",
    "Nombre d'utilisateurs": "Participants",
    "Moyenne messages/jour": "Messages par jour",
    "Longueur moyenne msg": "Caractères par message",
}


def _valeurs_par_defaut():
    nom = ""
    if current_user.is_authenticated:
        nom = current_user.full_name or current_user.username
    return {
        "author": nom,
        "chat_name": "",
        "start_date": "",
        "password": secrets.token_hex(3),
    }


def _formulaire(error=None, valeurs=None):
    return render_template("whatsapp.html", error=error, form=valeurs or _valeurs_par_defaut())


def _nom_discussion(nom_fichier):
    """« WhatsApp Chat with Les amis.txt » → « Les amis »."""
    nom = os.path.splitext(os.path.basename(nom_fichier))[0]
    nom = re.sub(r"^(WhatsApp Chat with|Discussion WhatsApp avec)\s+", "", nom, flags=re.I)
    return nom.strip() or "Discussion"


def _deverrouiller(upload_id):
    ouverts = set(session.get("whatsapp_ouverts", []))
    ouverts.add(upload_id)
    session["whatsapp_ouverts"] = sorted(ouverts)


def _formater_periode(periode):
    """« 2026-09-09 → 2026-10-05 » → « du 09/09/2026 au 05/10/2026 »."""
    debut, _, fin = periode.partition(" → ")
    try:
        return (
            f"du {datetime.strptime(debut, '%Y-%m-%d'):%d/%m/%Y} "
            f"au {datetime.strptime(fin, '%Y-%m-%d'):%d/%m/%Y}"
        )
    except ValueError:
        return periode


def _lire_rapport(rapport):
    """Extrait du statistiques.txt les chiffres clés et les avertissements."""
    resume = []
    avertissements = []
    for ligne in rapport.splitlines():
        # La suite du rapport cite des messages, qui peuvent contenir n'importe quoi
        if "Le plus gros message" in ligne:
            break
        if ligne.startswith(("⚠️", "❌")):
            avertissements.append(ligne.lstrip("⚠️❌ "))
        elif "Période analysée" in ligne:
            resume.append(("Période", _formater_periode(ligne.split(":", 1)[1].strip())))
        else:
            for cle, libelle in RESUME.items():
                if cle in ligne and ":" in ligne:
                    valeur = ligne.split(":", 1)[1].strip().replace(" caractères", "")
                    valeur = valeur.replace(".", ",")  # 33.22 → 33,22
                    resume.append((libelle, valeur))
    return resume, avertissements


def _extraire_discussion(archive):
    """(nom, contenu) du fichier .txt de l'export. ValueError si l'archive ne convient pas."""
    try:
        with zipfile.ZipFile(archive) as zip_ref:
            textes = [i for i in zip_ref.infolist() if i.filename.lower().endswith(".txt")]
            if not textes:
                raise ValueError("Aucun fichier .txt trouvé dans le zip.")
            # La discussion est à la racine ; un média .txt peut être dans un sous-dossier
            info = min(textes, key=lambda i: i.filename.count("/"))
            if info.file_size > TAILLE_MAX_TXT:
                raise ValueError("Discussion trop volumineuse.")
            return os.path.basename(info.filename), zip_ref.read(info)
    except (zipfile.BadZipFile, RuntimeError) as e:
        raise ValueError("Archive ZIP invalide.") from e


def _analyser(texte, start_date):
    """Analyse la discussion dans un dossier temporaire : {nom du fichier: contenu}."""
    # Import tardif : pandas et matplotlib ralentiraient le démarrage de tout le site
    from app.utils.stats_final import analyser_chat_whatsapp

    with tempfile.TemporaryDirectory() as dossier:
        txt_path = os.path.join(dossier, "discussion.txt")
        with open(txt_path, "wb") as f:
            f.write(texte)
        sortie = os.path.join(dossier, "sortie")
        os.makedirs(sortie)
        analyser_chat_whatsapp(txt_path, start_date, sortie)
        fichiers = {}
        for nom in os.listdir(sortie):
            with open(os.path.join(sortie, nom), "rb") as f:
                fichiers[nom] = f.read()
        return fichiers


@whatsapp_bp.route("/", methods=["GET"])
def whatsapp_form():
    current_app.whatsapp_logger.info(f"[{request.remote_addr}] à ouvert la page whatsapp")
    return _formulaire()


@whatsapp_bp.route("/upload", methods=["POST"])
def upload():
    valeurs = {
        "author": request.form.get("author", "").strip(),
        "chat_name": request.form.get("chat_name", "").strip(),
        "start_date": request.form.get("start_date", "").strip(),
        "password": request.form.get("password", "").strip(),
    }
    zipfile_obj = request.files.get("zipfile")
    chat_os = request.form.get("os") or "android"
    cur_date = datetime.now()

    if not valeurs["password"]:
        return _formulaire("Choisissez un mot de passe.", valeurs)

    if valeurs["start_date"]:
        try:
            start_date = datetime.strptime(valeurs["start_date"], "%Y-%m-%d")
        except ValueError:
            return _formulaire("Format de date invalide.", valeurs)
    else:
        start_date = DEBUT_PAR_DEFAUT

    if not zipfile_obj or not zipfile_obj.filename.lower().endswith(".zip"):
        return _formulaire("Le fichier doit être une archive .zip.", valeurs)

    try:
        nom_txt, texte = _extraire_discussion(zipfile_obj.stream)
    except ValueError as e:
        return _formulaire(str(e), valeurs)

    fichiers = _analyser(texte, start_date)

    upload_entry = WhatsappUpload(
        author=valeurs["author"] or "Anonyme",
        start_date=start_date,
        password=valeurs["password"],
        chat_name=valeurs["chat_name"] or _nom_discussion(nom_txt),
        chat_os=chat_os,
        cur_date=cur_date,
    )
    db.session.add(upload_entry)
    db.session.flush()  # attribue l'identifiant
    upload_id = upload_entry.id
    for nom, contenu in fichiers.items():
        db.session.add(WhatsappFichier(upload_id=upload_id, nom=nom, contenu=contenu))
    db.session.commit()

    current_app.whatsapp_logger.info(f"[{request.remote_addr}] à uploade qqch")
    # Celui qui vient de créer l'analyse n'a pas à retaper son mot de passe
    _deverrouiller(upload_id)
    return redirect(url_for("whatsapp.stats", upload_id=upload_id))


@whatsapp_bp.route("/stats/<int:upload_id>", methods=["GET", "POST"])
def stats(upload_id):
    upload_entry = db.session.get(WhatsappUpload, upload_id)

    if not upload_entry:
        return "Projet introuvable", 404

    titre = upload_entry.chat_name

    if request.method == "POST":
        user_password = request.form.get("password")
        if not user_password or user_password != upload_entry.password:
            return render_template(
                "whatsapp_password.html", titre=titre, error="Mot de passe incorrect."
            )
        _deverrouiller(upload_id)
    elif upload_id not in session.get("whatsapp_ouverts", []):
        return render_template("whatsapp_password.html", titre=titre)

    noms = db.session.query(WhatsappFichier.nom).filter_by(upload_id=upload_id)
    fichiers = sorted(nom for (nom,) in noms)
    images = [
        (f, LEGENDES_IMAGES.get(f, "")) for f in fichiers if f.lower().endswith((".png", ".jpg"))
    ]

    rapport = ""
    if "statistiques.txt" in fichiers:
        contenu = db.session.get(WhatsappFichier, (upload_id, "statistiques.txt")).contenu
        rapport = contenu.decode("utf-8").strip()

    resume, avertissements = _lire_rapport(rapport)

    return render_template(
        "whatsapp_stats.html",
        upload_id=upload_id,
        titre=titre,
        auteur=upload_entry.author,
        images=images,
        resume=resume,
        avertissements=avertissements,
        rapport=rapport,
    )


@whatsapp_bp.route("/stats/<int:upload_id>/<nom>")
def image(upload_id, nom):
    """Image d'une analyse, réservée à qui a donné le mot de passe."""
    if upload_id not in session.get("whatsapp_ouverts", []) or nom not in LEGENDES_IMAGES:
        abort(404)
    fichier = db.get_or_404(WhatsappFichier, (upload_id, nom))
    reponse = Response(fichier.contenu, mimetype="image/png")
    reponse.headers["Cache-Control"] = "private, max-age=86400"
    return reponse
