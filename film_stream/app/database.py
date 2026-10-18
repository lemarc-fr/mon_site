import sqlite3
import os
from flask import g, current_app


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"],
            detect_types=sqlite3.PARSE_DECLTYPES,
        )
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db(db_path):
    """Appelé depuis create_app() avec le chemin résolu depuis config."""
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
