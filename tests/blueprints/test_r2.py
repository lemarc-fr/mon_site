"""Drive, films et upload avec Cloudflare R2 (faux client en mémoire)."""

import io
import zipfile

import pytest
from conftest import MOT_DE_PASSE_ADMIN

ADMIN = {"X-Admin-Token": "token-de-test"}


@pytest.fixture
def drive(r2):
    r2.objets.update(
        {
            "drive/cours.pdf": b"%PDF",
            "drive/Maths/a.txt": "é".encode(),
            "drive/Maths/TP/b.docx": b"DOCX",
            "drive/.gitignore": b"x",
            "films/film_1.mp4": b"mp4",
        }
    )
    return r2


def connexion(client):
    r = client.post("/auth/login", data={"username": "Marc", "password": MOT_DE_PASSE_ADMIN})
    assert r.status_code == 302


def test_liste(client_r2, drive):
    page = client_r2.get("/drive/").get_data(as_text=True)
    assert "cours.pdf" in page and "Maths/" in page
    assert ".gitignore" not in page and "film_1" not in page
    page = client_r2.get("/drive/?path=Maths").get_data(as_text=True)
    assert "a.txt" in page and "TP/" in page and "b.docx" not in page
    assert client_r2.get("/drive/?path=Absent").status_code == 404
    assert client_r2.get("/drive/?path=..").status_code == 403


def test_parcourir_le_drive_ne_multiplie_pas_les_requetes(client_r2, drive):
    for _ in range(20):
        client_r2.get("/drive/?path=Maths")
    assert drive.listes == 1


def test_telechargement_direct(client_r2, drive):
    r = client_r2.get("/drive/drive_download?path=cours.pdf")
    assert r.status_code == 302
    assert r.headers["Location"].startswith("https://r2.test/drive/cours.pdf")
    assert client_r2.get("/drive/drive_download?path=../films/film_1.mp4").status_code == 403


def test_zip(client_r2, drive):
    r = client_r2.get("/drive/drive_download?path=Maths")
    z = zipfile.ZipFile(io.BytesIO(r.data))
    assert z.testzip() is None
    assert {n: z.read(n) for n in z.namelist()} == {"a.txt": "é".encode(), "TP/b.docx": b"DOCX"}
    r = client_r2.post(
        "/drive/drive_download_bulk", data={"selected_paths": ["cours.pdf", "Maths", "../films"]}
    )
    noms = zipfile.ZipFile(io.BytesIO(r.data)).namelist()
    assert sorted(noms) == ["Maths/TP/b.docx", "Maths/a.txt", "cours.pdf"]


def test_apercu(client_r2, drive):
    assert client_r2.get("/drive/drive_preview?path=cours.pdf").status_code == 302
    r = client_r2.get("/drive/drive_preview?path=Maths/a.txt")
    assert r.get_data(as_text=True) == "é"


def lien(client, **corps):
    return client.post("/admin/upload/lien", json=corps)


def test_upload_admin(client_r2, drive):
    assert lien(client_r2, folder="", name="n.txt", size=5).status_code == 302
    connexion(client_r2)
    r = lien(client_r2, folder="Maths", name="../n.txt", size=5)
    assert r.get_json()["url"] == "https://r2.test/drive/Maths/n.txt?op=put_object&taille=5"
    assert lien(client_r2, folder="..", name="n.txt", size=5).status_code == 400
    assert lien(client_r2, folder="Maths", name="a.txt", size=5).status_code == 409
    assert lien(client_r2, folder="", name="n.txt", size="5").status_code == 400
    assert client_r2.post("/admin/upload", data={"folder": ""}).status_code == 405


def test_quota_du_drive(client_r2, drive):
    connexion(client_r2)
    occupe = sum(len(o) for o in drive.objets.values())  # films compris
    assert lien(client_r2, folder="", name="n.bin", size=1000 - occupe).status_code == 200
    r = lien(client_r2, folder="", name="n.bin", size=1001 - occupe)
    assert r.status_code == 507
    assert "Stockage plein" in r.get_json()["error"]


def test_ajout_de_film(client_r2, r2):
    corps = {"titre": "Tenet", "taille_video": 3, "taille_sous_titres": 6, "sous_titres": 1}
    r = client_r2.post("/stream/api/admin/films", json=corps, headers=ADMIN)
    assert r.status_code == 201
    film = r.get_json()
    assert film["envoi_video"] == "https://r2.test/films/film_1.mp4?op=put_object&taille=3"
    # Invisible tant que la vidéo n'est pas arrivée
    pret = f"/stream/api/admin/films/{film['id']}/pret"
    assert client_r2.post(pret, headers=ADMIN).status_code == 409
    assert client_r2.get("/stream/api/films").get_json() == []

    r2.objets.update({"films/film_1.mp4": b"mp4", "films/film_1.vtt": b"WEBVTT"})
    assert client_r2.post(pret, headers=ADMIN).status_code == 200
    assert [f["titre"] for f in client_r2.get("/stream/api/films").get_json()] == ["Tenet"]
    infos = client_r2.get(f"/stream/api/films/{film['id']}").get_json()
    assert infos["url_video"].startswith("https://r2.test/films/film_1.mp4?op=get_object")
    assert client_r2.get(infos["url_sous_titres"]).data == b"WEBVTT"

    client_r2.delete(f"/stream/api/admin/films/{film['id']}", headers=ADMIN)
    assert r2.objets == {}


def test_quota_des_films(client_r2, r2):
    corps = {"titre": "Trop long", "taille_video": 1001}
    r = client_r2.post("/stream/api/admin/films", json=corps, headers=ADMIN)
    assert r.status_code == 507
    # L'emplacement n'est pas resté réservé
    slots = client_r2.get("/stream/api/admin/slots", headers=ADMIN).get_json()
    assert all(s["libre"] for s in slots)
    del corps["taille_video"]
    r = client_r2.post("/stream/api/admin/films", json=corps, headers=ADMIN)
    assert r.status_code == 400


def test_token_vide_ferme_l_administration(client_r2):
    client_r2.application.config["FILM_STREAM_ADMIN_TOKEN"] = ""
    r = client_r2.get("/stream/api/admin/slots", headers={"X-Admin-Token": ""})
    assert r.status_code == 401
