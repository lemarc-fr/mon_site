# app/utils/models.py

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class WhatsappUpload(db.Model):
    __tablename__ = "whatsapp_uploads"

    id = db.Column(db.Integer, primary_key=True)
    author = db.Column(db.String, nullable=False)
    start_date = db.Column(db.DateTime, nullable=False)
    password = db.Column(db.String, nullable=False)
    chat_name = db.Column(db.String, nullable=False)
    chat_os = db.Column(db.String, nullable=False)
    cur_date = db.Column(db.DateTime, default=datetime.utcnow)
