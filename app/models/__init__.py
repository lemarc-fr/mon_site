from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from .roles import Role, user_roles
from .user import User
from .whatsapp_model import WhatsappFichier, WhatsappUpload
