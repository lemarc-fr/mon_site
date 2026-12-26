import io
import os

from conftest import MOT_DE_PASSE_ADMIN

from app.models import db
from app.models.user import User


def setup_drive(monkeypatch, tmp_path):
    base = tmp_path / "drive"
    base.mkdir()
    (base / ".git").mkdir()  # never offered as a destination
    (base / "dirA").mkdir()
    (base / "dirA" / "sub").mkdir()
    (base / "dirA" / "existing.txt").write_text("original", encoding="utf-8")

    import app.routes.drive as drv

    monkeypatch.setattr(drv, "BASE_DRIVE", os.path.realpath(str(base)))
    return base


def login(client, username="Marc", password=MOT_DE_PASSE_ADMIN):
    resp = client.post("/auth/login", data={"username": username, "password": password})
    assert resp.status_code in (301, 302)


def upload(client, folder, *files):
    data = {"folder": folder, "files": [(io.BytesIO(content), name) for name, content in files]}
    return client.post(
        "/admin/upload", data=data, content_type="multipart/form-data", follow_redirects=True
    )


def test_dashboard_links_to_upload(client):
    login(client)
    resp = client.get("/admin/dashboard")
    assert resp.status_code == 200
    assert b"/admin/upload" in resp.data


def test_upload_page_lists_drive_folders(monkeypatch, tmp_path, client):
    setup_drive(monkeypatch, tmp_path)
    login(client)
    resp = client.get("/admin/upload")
    assert resp.status_code == 200
    assert b'value="dirA"' in resp.data
    assert b'value="dirA/sub"' in resp.data
    assert b".git" not in resp.data


def test_upload_saves_file_in_selected_folder(monkeypatch, tmp_path, client):
    base = setup_drive(monkeypatch, tmp_path)
    login(client)
    resp = upload(client, "dirA/sub", ("Résumé.docx", b"DOCX"))
    assert resp.status_code == 200
    assert (base / "dirA" / "sub" / "Résumé.docx").read_bytes() == b"DOCX"
    assert "a été ajouté au drive" in resp.get_data(as_text=True)


def test_upload_does_not_overwrite_existing_file(monkeypatch, tmp_path, client):
    base = setup_drive(monkeypatch, tmp_path)
    login(client)
    resp = upload(client, "dirA", ("existing.txt", b"new"))
    assert (base / "dirA" / "existing.txt").read_text(encoding="utf-8") == "original"
    assert "existe déjà" in resp.get_data(as_text=True)


def test_upload_rejects_folder_outside_drive(monkeypatch, tmp_path, client):
    setup_drive(monkeypatch, tmp_path)
    login(client)
    resp = upload(client, "..", ("evil.txt", b"x"))
    assert "Dossier de destination invalide" in resp.get_data(as_text=True)
    assert not (tmp_path / "evil.txt").exists()


def test_upload_strips_directories_from_filename(monkeypatch, tmp_path, client):
    base = setup_drive(monkeypatch, tmp_path)
    login(client)
    upload(client, "dirA", ("../../evil.txt", b"x"))
    assert not (tmp_path / "evil.txt").exists()
    assert (base / "dirA" / "evil.txt").read_bytes() == b"x"


def test_upload_requires_login(monkeypatch, tmp_path, client):
    setup_drive(monkeypatch, tmp_path)
    resp = client.get("/admin/upload", follow_redirects=False)
    assert resp.status_code in (301, 302)
    assert resp.headers.get("Location", "").startswith("/auth/login")


def test_upload_forbidden_for_non_admin(monkeypatch, tmp_path, client):
    base = setup_drive(monkeypatch, tmp_path)
    with client.application.app_context():
        user = User(username="visiteur")
        user.set_password("secret")
        db.session.add(user)
        db.session.commit()
    login(client, "visiteur", "secret")

    assert client.get("/admin/upload").status_code == 401
    resp = client.post(
        "/admin/upload",
        data={"folder": "dirA", "files": [(io.BytesIO(b"x"), "intrus.txt")]},
        content_type="multipart/form-data",
    )
    assert resp.status_code == 401
    assert not (base / "dirA" / "intrus.txt").exists()
