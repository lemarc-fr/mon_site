"""
Copie les données du Raspberry Pi vers Neon (Postgres) et Cloudflare R2.

À lancer sur le Pi, avec DATABASE_URL et R2_* dans .env :

    python bin/migrer_donnees.py --simuler   # affiche ce qui serait copié
    python bin/migrer_donnees.py

Rien n'est modifié ni supprimé sur le Pi. Le script peut être relancé : les lignes déjà
présentes et les fichiers de même taille sont ignorés.
"""

import argparse
import os
import sqlite3
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)

from sqlalchemy import DateTime, func, insert, select, text  # noqa: E402

from app import create_app  # noqa: E402
from app.models import (  # noqa: E402
    Film,
    Role,
    User,
    WhatsappFichier,
    WhatsappUpload,
    db,
    user_roles,
)
from app.utils.stockage import StockageLocal, r2_actif, stockage  # noqa: E402


def lignes(chemin, table):
    """Lignes d'une table SQLite, ouverte en lecture seule ([] si la base n'existe pas)."""
    if not os.path.exists(chemin):
        print(f"  (absente : {chemin})")
        return []
    conn = sqlite3.connect(f"file:{chemin}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        return [dict(ligne) for ligne in conn.execute(f"SELECT * FROM {table}")]
    except sqlite3.OperationalError:
        print(f"  (pas de table {table} dans {chemin})")
        return []
    finally:
        conn.close()


def copier_table(session, table, source, cles, simuler):
    from datetime import datetime

    colonnes = {c.name: c for c in table.columns}
    presentes = {tuple(ligne) for ligne in session.execute(select(*[table.c[c] for c in cles]))}
    nouvelles = []
    for ligne in source:
        if tuple(ligne[c] for c in cles) in presentes:
            continue
        ligne = {k: v for k, v in ligne.items() if k in colonnes}
        for nom, valeur in ligne.items():
            if isinstance(colonnes[nom].type, DateTime) and isinstance(valeur, str):
                ligne[nom] = datetime.fromisoformat(valeur)
        nouvelles.append(ligne)
    print(f"  {table.name} : {len(nouvelles)} à copier, {len(source) - len(nouvelles)} déjà là")
    if nouvelles and not simuler:
        session.execute(insert(table), nouvelles)


def verifier_conflits(session, table, source, identite):
    """Arrête tout si un identifiant du Pi désigne déjà autre chose dans la base d'arrivée.

    Les identifiants sont gardés tels quels : ils figurent dans les liens partagés.
    """
    attendus = {ligne["id"]: tuple(ligne[c] for c in identite) for ligne in source}
    for id_, *valeurs in session.execute(select(table.c.id, *[table.c[c] for c in identite])):
        meme_id = attendus.get(id_)
        ailleurs = table.name == "users" and tuple(valeurs) in attendus.values()
        if (meme_id is not None or ailleurs) and meme_id != tuple(valeurs):
            sys.exit(
                f"Conflit dans {table.name} : la ligne {id_} de la base d'arrivée ne vient pas "
                "du Pi. La supprimer, puis relancer. Rien n'a été copié."
            )


def recaler_compteur(session, table):
    """Après une copie avec identifiants, Postgres doit reprendre la numérotation au-dessus."""
    if session.get_bind(clause=table).dialect.name != "postgresql":
        return
    maximum = session.execute(select(func.max(table.c.id))).scalar()
    if maximum:
        session.execute(
            text("SELECT setval(pg_get_serial_sequence(:t, 'id'), :m)"),
            {"t": table.name, "m": maximum},
        )


def copier_bases(options):
    print("Bases de données")
    s = db.session
    roles = lignes(options.app_db, "roles")
    # Les rôles existent déjà dans la base d'arrivée, peut-être avec d'autres identifiants
    arrivee = {r.name: r.id for r in Role.query}
    role_id = {r["id"]: arrivee[r["name"]] for r in roles if r["name"] in arrivee}

    utilisateurs = lignes(options.app_db, "users")
    analyses = lignes(options.app_db, "whatsapp_uploads")
    films = lignes(options.films_db, "films")
    # Tout vérifier avant d'écrire quoi que ce soit
    verifier_conflits(s, User.__table__, utilisateurs, ["username"])
    verifier_conflits(s, WhatsappUpload.__table__, analyses, ["author", "chat_name", "password"])
    verifier_conflits(s, Film.__table__, films, ["film_slot", "titre"])

    copier_table(s, User.__table__, utilisateurs, ["id"], options.simuler)
    liens = [
        {"user_id": lien["user_id"], "role_id": role_id[lien["role_id"]]}
        for lien in lignes(options.app_db, "user_roles")
        if lien["role_id"] in role_id
    ]
    copier_table(s, user_roles, liens, ["user_id", "role_id"], options.simuler)

    copier_table(s, WhatsappUpload.__table__, analyses, ["id"], options.simuler)
    fichiers = []
    for analyse in analyses:
        sortie = os.path.join(options.whatsapp, str(analyse["id"]), "sortie")
        for nom in os.listdir(sortie) if os.path.isdir(sortie) else []:
            with open(os.path.join(sortie, nom), "rb") as f:
                fichiers.append({"upload_id": analyse["id"], "nom": nom, "contenu": f.read()})
    copier_table(s, WhatsappFichier.__table__, fichiers, ["upload_id", "nom"], options.simuler)

    if not options.simuler:
        s.commit()  # les films passent par une autre connexion (bind « films »)

    copier_table(s, Film.__table__, films, ["id"], options.simuler)

    if not options.simuler:
        for modele in (User, WhatsappUpload, Film):
            recaler_compteur(s, modele.__table__)
        s.commit()


def copier_fichiers(titre, dossier, prefixe, options):
    print(f"{titre} : {dossier}")
    if not os.path.isdir(dossier):
        print("  (dossier absent)")
        return
    source = StockageLocal(dossier)
    arrivee = stockage(prefixe, dossier)
    presents = dict(arrivee._objets(prefixe))
    a_copier = []
    for rel in source.fichiers(""):
        if any(partie.startswith(".git") for partie in rel.split("/")):
            continue
        taille = os.path.getsize(source.chemin_local(rel))
        if presents.get(prefixe + rel) != taille:
            a_copier.append((rel, taille))
    total = sum(taille for _, taille in a_copier)
    print(f"  {len(a_copier)} fichiers à copier ({total / 1e9:.2f} Go), {len(presents)} déjà là")
    arrivee.verifier_quota(total)
    if options.simuler:
        return
    for i, (rel, taille) in enumerate(a_copier, 1):
        print(f"  [{i}/{len(a_copier)}] {rel} ({taille / 1e6:.1f} Mo)", flush=True)
        arrivee.client.upload_file(source.chemin_local(rel), arrivee.bucket, prefixe + rel)


def main():
    statique = os.path.join(RACINE, "app", "static")
    instance = os.path.join(RACINE, "app", "instance")
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--simuler", action="store_true", help="n'écrit rien")
    p.add_argument("--app-db", default=os.path.join(instance, "app.db"))
    p.add_argument("--films-db", default=os.path.join(instance, "films.db"))
    p.add_argument("--videos", default=os.path.join(statique, "film_stream", "video"))
    p.add_argument("--drive", default=os.path.join(statique, "drive", "drive"))
    p.add_argument("--whatsapp", default=os.path.join(statique, "whatsapp", "whatsapp_export"))
    options = p.parse_args()

    if not os.environ.get("DATABASE_URL"):
        # app.config a déjà chargé .env à l'import
        sys.exit("DATABASE_URL manque : ajouter l'adresse de la base Neon dans .env.")
    # INIT_DB crée les tables ; sans ADMIN_PASSWORD, pas de compte qui gênerait la copie
    app = create_app({"INIT_DB": True, "ADMIN_PASSWORD": None, "LOG_DIR": None})
    if not r2_actif(app.config):
        sys.exit("Variables R2_* manquantes dans .env.")
    with app.app_context():
        copier_bases(options)
        copier_fichiers("Films", options.videos, "films/", options)
        copier_fichiers("Drive", options.drive, "drive/", options)
    print("Simulation terminée." if options.simuler else "Copie terminée.")


if __name__ == "__main__":
    main()
