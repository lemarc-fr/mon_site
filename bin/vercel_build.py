"""Étapes Python du build Vercel : version affichée à l'accueil, tables de la base."""

import json
import os
import sys
from datetime import date

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RACINE)


def version_du_site():
    from app.routes.main import get_last_commit

    commit = get_last_commit(RACINE)
    message = os.environ.get("VERCEL_GIT_COMMIT_MESSAGE", "")
    if commit is None and message:
        commit = {
            "sha": os.environ.get("VERCEL_GIT_COMMIT_SHA", "")[:7],
            "date": date.today().isoformat(),
            "message": message.splitlines()[0],
        }
    return commit


def main():
    from app import create_app, init_db

    with open(os.path.join(RACINE, "app", "build_info.json"), "w", encoding="utf-8") as f:
        json.dump({"site": version_du_site()}, f, ensure_ascii=False)

    with create_app().app_context():
        init_db()
    print("Base prête.")


if __name__ == "__main__":
    main()
