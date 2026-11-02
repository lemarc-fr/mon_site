import io
import zipfile

import pytest

EXPORT = """09/09/2026, 18:37 - Messages and calls are end-to-end encrypted.
09/09/2026, 18:40 - Alice: Salut tout le monde 😀
09/09/2026, 18:41 - Bob: Coucou
09/09/2026, 18:42 - Alice: <Media omitted>
10/09/2026, 09:15 - Bob: Message
sur deux lignes
10/09/2026, 09:16 - Alice: Ok
"""


@pytest.fixture
def export_dir(monkeypatch, tmp_path):
    import app.routes.whatsapp as wa

    monkeypatch.setattr(wa, "EXPORT_DIR", str(tmp_path / "exports"))
    return tmp_path / "exports"


def _zip(nom="WhatsApp Chat with Les amis.txt"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(nom, EXPORT)
    buf.seek(0)
    return buf


def _upload(client, **champs):
    data = {"author": "Marc", "password": "abc123", "start_date": "", "chat_name": ""}
    data.update(champs)
    data["zipfile"] = (_zip(), "WhatsApp Chat with Les amis.zip")
    return client.post("/whatsapp/upload", data=data, content_type="multipart/form-data")


def test_formulaire_prerempli(client):
    r = client.get("/whatsapp/")
    assert r.status_code == 200
    # Un mot de passe est proposé d'office
    assert b'name="password"' in r.data
    assert b'value=""' not in r.data.split(b'name="password"')[1].split(b">")[0]


def test_upload_sans_date_ouvre_les_stats_directement(client, export_dir):
    r = _upload(client)
    assert r.status_code == 302
    url = r.headers["Location"]

    r = client.get(url)
    assert r.status_code == 200
    # Nom de discussion déduit du fichier, pas de nouvelle demande de mot de passe
    assert b"Les amis" in r.data
    assert b"Messages par jour" in r.data
    assert b'type="password"' not in r.data


def test_stats_demande_le_mot_de_passe_aux_autres(client, app_instance, export_dir):
    url = _upload(client).headers["Location"]

    autre = app_instance.test_client()
    r = autre.get(url)
    assert b'type="password"' in r.data

    r = autre.post(url, data={"password": "faux"})
    assert b"Mot de passe incorrect" in r.data

    r = autre.post(url, data={"password": "abc123"})
    assert b"Messages par jour" in r.data
    # Une fois déverrouillé, plus besoin de le retaper
    assert b'type="password"' not in autre.get(url).data


def test_date_trop_recente_affiche_un_avertissement(client, export_dir):
    url = _upload(client, start_date="2030-01-01").headers["Location"]
    r = client.get(url)
    assert "toute la discussion est analysée".encode() in r.data
