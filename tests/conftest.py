import io

import pytest
from botocore.exceptions import ClientError

from app import create_app

MOT_DE_PASSE_ADMIN = "mot-de-passe-de-test"


@pytest.fixture
def config_test(tmp_path):
    return {
        "TESTING": True,
        "SECRET_KEY": "cle-de-test",
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}",
        "INIT_DB": True,
        "ADMIN_PASSWORD": MOT_DE_PASSE_ADMIN,
        "LOG_DIR": str(tmp_path / "logs"),
        "FILM_STREAM_DATABASE": str(tmp_path / "films.db"),
        "FILM_STREAM_VIDEO_DIR": str(tmp_path / "video"),
        "FILM_STREAM_ADMIN_TOKEN": "token-de-test",
        # Jamais le vrai bucket, même si .env le configure
        "R2_ENDPOINT": None,
        # Avoid CSRF or other side-effects if forms are introduced later
        "WTF_CSRF_ENABLED": False,
    }


@pytest.fixture
def app_instance(config_test):
    """Create and configure a new app instance for each test."""
    # DB is created and seeded in app factory
    yield create_app(config_test)


@pytest.fixture
def client(app_instance):
    return app_instance.test_client()


class FauxR2:
    """Client S3 en mémoire, avec les seules méthodes utilisées par StockageR2."""

    def __init__(self):
        self.objets = {}
        self.listes = 0  # requêtes ListObjects (facturées)

    def get_paginator(self, nom):
        assert nom == "list_objects_v2"
        return self

    def paginate(self, Bucket, Prefix):  # noqa: N803
        self.listes += 1
        cles = sorted(c for c in self.objets if c.startswith(Prefix))
        yield {"Contents": [{"Key": c, "Size": len(self.objets[c])} for c in cles]}

    def head_object(self, Bucket, Key):  # noqa: N803
        if Key not in self.objets:
            raise ClientError({"ResponseMetadata": {"HTTPStatusCode": 404}}, "HeadObject")

    def get_object(self, Bucket, Key):  # noqa: N803
        class Corps(io.BytesIO):
            def iter_chunks(self, taille):
                while bloc := self.read(taille):
                    yield bloc

        return {"Body": Corps(self.objets[Key])}

    def delete_object(self, Bucket, Key):  # noqa: N803
        self.objets.pop(Key, None)

    def generate_presigned_url(self, operation, Params, ExpiresIn):  # noqa: N803
        taille = f"&taille={Params['ContentLength']}" if "ContentLength" in Params else ""
        return f"https://r2.test/{Params['Key']}?op={operation}{taille}"


@pytest.fixture
def r2(monkeypatch):
    faux = FauxR2()
    monkeypatch.setattr("app.utils.stockage.client_r2", lambda _config: faux)
    return faux


@pytest.fixture
def client_r2(config_test, r2):
    """Client d'une application configurée avec R2 (quota de 1 000 octets)."""
    acces = dict.fromkeys(("R2_ENDPOINT", "R2_BUCKET", "R2_ACCESS_KEY_ID"), "test")
    app = create_app(
        {**config_test, **acces, "R2_SECRET_ACCESS_KEY": "test", "R2_QUOTA_GO": 1000 / 1e9}
    )
    return app.test_client()
