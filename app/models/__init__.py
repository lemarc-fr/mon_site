from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

from .whatsapp_model import WhatsappUpload
from .user import User
from .roles import Role, user_roles

