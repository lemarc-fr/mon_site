
from app.models import db
from flask_login import UserMixin
from passlib.hash import bcrypt
from .roles import user_roles

class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    full_name = db.Column(db.String(255), nullable=True)
    email = db.Column(db.String(255), unique=False, nullable=True)
    password_hash = db.Column(db.String(200), nullable=True)
    oauth_provider = db.Column(db.String(50), nullable=True)
    oauth_sub = db.Column(db.String(255), nullable=True)
    avatar_url = db.Column(db.String(512), nullable=True)

    roles = db.relationship(
        "Role",
        secondary=user_roles,
        backref=db.backref("users", lazy="dynamic"),
        lazy="dynamic"
    )

    __table_args__ = (
        db.UniqueConstraint('oauth_provider', 'oauth_sub', name='uq_oauth_identity'),
    )

    def set_password(self, password):
        self.password_hash = bcrypt.hash(password)

    def check_password(self, password):
        if not self.password_hash:
            return False
        return bcrypt.verify(password, self.password_hash)

    def has_role(self, role_name):
        return self.roles.filter_by(name=role_name).first() is not None
