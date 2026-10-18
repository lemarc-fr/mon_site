"""Base SQLite de film_stream (films.db), séparée de la base SQLAlchemy du site."""

import sqlite3

from flask import current_app, g


def get_db():
    if "film_stream_db" not in g:
        g.film_stream_db = sqlite3.connect(
            current_app.config["FILM_STREAM_DATABASE"],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.film_stream_db.row_factory = sqlite3.Row
    return g.film_stream_db


def close_db(e=None):
    db = g.pop("film_stream_db", None)
    if db is not None:
        db.close()


def init_db(db_path):
    """Appelé à l'enregistrement du blueprint avec le chemin résolu depuis la config."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS films (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            film_slot   INTEGER UNIQUE NOT NULL,
            titre       TEXT NOT NULL,
            langue      TEXT DEFAULT 'fr',
            sous_titres INTEGER DEFAULT 0,
            chemin_src  TEXT NOT NULL,
            notes       TEXT DEFAULT '',
            status      TEXT NOT NULL DEFAULT 'ready',
            created_at  TEXT DEFAULT (datetime('now')),
            updated_at  TEXT DEFAULT (datetime('now'))
        )
    """)
    # Migration : ajoute la colonne status sur les bases existantes
    try:
        conn.execute("ALTER TABLE films ADD COLUMN status TEXT NOT NULL DEFAULT 'ready'")
        conn.commit()
    except sqlite3.OperationalError:
        pass  # La colonne existe déjà
    conn.commit()
    conn.close()
