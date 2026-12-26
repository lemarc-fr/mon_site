import io
import zipfile

EXPORT = """09/09/2026, 18:37 - Messages and calls are end-to-end encrypted.
09/09/2026, 18:40 - Alice: Salut tout le monde 😀
09/09/2026, 18:41 - Bob: Coucou
09/09/2026, 18:42 - Alice: <Media omitted>
10/09/2026, 09:15 - Bob: Message
sur deux lignes
10/09/2026, 09:16 - Alice: Ok
"""


def _zip(*noms):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for nom in noms or ("WhatsApp Chat with Les amis.txt",):
            z.writestr(nom, EXPORT)
    buf.seek(0)
    return buf


def _upload(client, archive=None, **champs):
    data = {"author": "Marc", "password": "abc123", "start_date": "", "chat_name": ""}
    data.update(champs)
    data["zipfile"] = (archive or _zip(), "WhatsApp Chat with Les amis.zip")
    return client.post("/whatsapp/upload", data=data, content_type="multipart/form-data")


def test_formulaire_prerempli(client):
    r = client.get("/whatsapp/")
    assert r.status_code == 200
    # Un mot de passe est proposé d'office
    assert b'name="password"' in r.data
    assert b'value=""' not in r.data.split(b'name="password"')[1].split(b">")[0]


def test_upload_sans_date_ouvre_les_stats_directement(client):
    r = _upload(client)
    assert r.status_code == 302
    url = r.headers["Location"]

    r = client.get(url)
    assert r.status_code == 200
    # Nom de discussion déduit du fichier, pas de nouvelle demande de mot de passe
    assert b"Les amis" in r.data
    assert b"Messages par jour" in r.data
    assert b'type="password"' not in r.data


def test_stats_demande_le_mot_de_passe_aux_autres(client, app_instance):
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


def test_date_trop_recente_affiche_un_avertissement(client):
    url = _upload(client, start_date="2030-01-01").headers["Location"]
    r = client.get(url)
    assert "toute la discussion est analysée".encode() in r.data


def test_images_reservees_a_qui_a_le_mot_de_passe(client, app_instance):
    url = _upload(client).headers["Location"]
    assert f'src="{url}/image_0.png"'.encode() in client.get(url).data
    image = client.get(f"{url}/image_0.png")
    assert image.data.startswith(b"\x89PNG")
    assert client.get(f"{url}/statistiques.txt").status_code == 404
    assert app_instance.test_client().get(f"{url}/image_0.png").status_code == 404


def test_archives_invalides(client):
    r = _upload(client, archive=io.BytesIO(b"pas un zip"))
    assert b"Archive ZIP invalide" in r.data
    r = _upload(client, archive=_zip("photo.jpg"))
    assert b"Aucun fichier .txt" in r.data
    # Un chemin qui remonte ne fait rien sortir du dossier temporaire
    assert _upload(client, archive=_zip("../../evil.txt")).status_code == 302
