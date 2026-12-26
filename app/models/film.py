from sqlalchemy import func

from app.models import db


class Film(db.Model):
    """Catalogue de /stream. En local, table de films.db (bind « films »)."""

    __tablename__ = "films"
    __bind_key__ = "films"

    id = db.Column(db.Integer, primary_key=True)
    film_slot = db.Column(db.Integer, unique=True, nullable=False)
    titre = db.Column(db.Text, nullable=False)
    langue = db.Column(db.Text, server_default="fr")
    sous_titres = db.Column(db.Integer, server_default="0")
    chemin_src = db.Column(db.Text, nullable=False)
    notes = db.Column(db.Text, server_default="")
    status = db.Column(db.Text, nullable=False, server_default="ready")
    # Texte, comme dans la base SQLite d'origine
    created_at = db.Column(db.Text, server_default=func.current_timestamp().cast(db.Text))
    updated_at = db.Column(db.Text, server_default=func.current_timestamp().cast(db.Text))

    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}
