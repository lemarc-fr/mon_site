from datetime import datetime

from app.models import db


class WhatsappUpload(db.Model):
    __tablename__ = "whatsapp_uploads"

    id = db.Column(db.Integer, primary_key=True)
    author = db.Column(db.String, nullable=False)
    start_date = db.Column(db.DateTime, nullable=False)
    password = db.Column(db.String, nullable=False)
    chat_name = db.Column(db.String, nullable=False)
    chat_os = db.Column(db.String, nullable=False)
    cur_date = db.Column(db.DateTime, default=datetime.utcnow)


class WhatsappFichier(db.Model):
    """Résultat d'une analyse : une image, ou statistiques.txt."""

    __tablename__ = "whatsapp_fichiers"

    upload_id = db.Column(
        db.Integer, db.ForeignKey("whatsapp_uploads.id", ondelete="CASCADE"), primary_key=True
    )
    nom = db.Column(db.String(100), primary_key=True)
    contenu = db.Column(db.LargeBinary, nullable=False)
