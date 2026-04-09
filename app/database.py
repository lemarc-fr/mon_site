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


def init_db():
    db_path = _get_db_path()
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
            created_at  TEXT DEFAULT (datetime('now')),
            updated_at  TEXT DEFAULT (datetime('now'))
        )
    """)
    conn.commit()
    conn.close()


def _get_db_path():
    """Utilisé avant le contexte app (init_db au démarrage)."""
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg_path = os.path.join(base, "config.py")
    cfg = {}
    with open(cfg_path) as f:
        exec(f.read(), cfg)
    return cfg.get("DATABASE", os.path.join(base, "films.db"))