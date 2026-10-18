import sqlite3

import pytest


@pytest.fixture
def admin_headers(app_instance):
    return {"X-Admin-Token": app_instance.config["FILM_STREAM_ADMIN_TOKEN"]}


def insert_film(app_instance, slot=1, titre="Inception", status="ready"):
    conn = sqlite3.connect(app_instance.config["FILM_STREAM_DATABASE"])
    cur = conn.execute(
        "INSERT INTO films (film_slot, titre, chemin_src, status) VALUES (?, ?, ?, ?)",
        (slot, titre, "/tmp/src.mkv", status),
    )
    conn.commit()
    conn.close()
    return cur.lastrowid


def test_stream_pages(client):
    r = client.get("/stream/")
    assert r.status_code == 200
    assert b'const STREAM_ROOT = "/stream/"' in r.data
    assert b"/static/film_stream/css/style.css" in r.data

    r = client.get("/stream/watch/1")
    assert r.status_code == 200
    assert b"const FILM_ID = 1;" in r.data
    assert b"/static/film_stream/js/video.min.js" in r.data

    assert client.get("/stream/admin").status_code == 200


def test_stream_list_only_ready_films(app_instance, client):
    insert_film(app_instance, slot=1, titre="Prêt")
    insert_film(app_instance, slot=2, titre="En cours", status="encoding")

    r = client.get("/stream/api/films")
    assert r.status_code == 200
    assert [f["titre"] for f in r.get_json()] == ["Prêt"]


def test_stream_get_film(app_instance, client):
    film_id = insert_film(app_instance)
    r = client.get(f"/stream/api/films/{film_id}")
    assert r.status_code == 200
    assert r.get_json()["titre"] == "Inception"

    assert client.get("/stream/api/films/999").status_code == 404


def test_stream_admin_requires_token(client, admin_headers):
    assert client.get("/stream/api/admin/slots").status_code == 401
    assert client.get("/stream/api/admin/slots", headers={"X-Admin-Token": "x"}).status_code == 401

    r = client.get("/stream/api/admin/slots", headers=admin_headers)
    assert r.status_code == 200
    slots = r.get_json()
    assert len(slots) == 10
    assert all(s["libre"] for s in slots)


def test_stream_admin_update_and_delete(app_instance, client, admin_headers, tmp_path):
    film_id = insert_film(app_instance, slot=3)
    video = tmp_path / "video" / "film_3.mp4"
    video.write_bytes(b"mp4")

    r = client.put(
        f"/stream/api/admin/films/{film_id}", json={"titre": "Tenet"}, headers=admin_headers
    )
    assert r.status_code == 200
    assert client.get(f"/stream/api/films/{film_id}").get_json()["titre"] == "Tenet"

    r = client.delete(f"/stream/api/admin/films/{film_id}", headers=admin_headers)
    assert r.status_code == 200
    assert not video.exists()
    assert client.get(f"/stream/api/films/{film_id}").status_code == 404


def test_stream_admin_add_film_missing_source(client, admin_headers):
    r = client.post(
        "/stream/api/admin/films",
        json={"titre": "Absent", "chemin_src": "/nexiste/pas.mkv"},
        headers=admin_headers,
    )
    assert r.status_code == 400
    assert "introuvable" in r.get_json()["error"]
