from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from .whatsapp_model import WhatsappUpload
from .blog import Post