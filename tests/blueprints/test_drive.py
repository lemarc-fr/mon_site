import io
import os
import zipfile


def setup_drive(monkeypatch, tmp_path):
    # Create an isolated drive structure
    base = tmp_path / "drive"
    base.mkdir()
    (base / ".git").mkdir()  # should be ignored in listing
    (base / "file1.txt").write_text("hello", encoding="utf-8")
    (base / "file2.jpg").write_bytes(b"\xff\xd8\xfffakejpeg\xff\xd9")
    sub = base / "dirA"
    sub.mkdir()
    (sub / "a.txt").write_text("A", encoding="utf-8")
    (sub / "b.bin").write_bytes(b"BIN")

    # Patch BASE_DRIVE used by routes
    import app.routes.drive as drv

    monkeypatch.setattr(drv, "BASE_DRIVE", os.path.realpath(str(base)))
    return base


def test_drive_root_lists_items(monkeypatch, tmp_path, client):
    base = setup_drive(monkeypatch, tmp_path)
    r = client.get("/drive/")
    assert r.status_code == 200
    body = r.data
    assert b"file1.txt" in body
    assert b"file2.jpg" in body
    assert b"dirA" in body
    assert b".git" not in body  # filtered out


def test_drive_path_traversal_forbidden(monkeypatch, tmp_path, client):
    setup_drive(monkeypatch, tmp_path)
    r = client.get("/drive/?path=..")
    assert r.status_code == 403


def test_drive_nonexistent_path_404(monkeypatch, tmp_path, client):
    setup_drive(monkeypatch, tmp_path)
    r = client.get("/drive/?path=doesnotexist")
    assert r.status_code == 404


def test_drive_download_file(monkeypatch, tmp_path, client):
    base = setup_drive(monkeypatch, tmp_path)
    r = client.get("/drive/drive_download", query_string={"path": "file1.txt"})
    assert r.status_code == 200
    cd = r.headers.get("Content-Disposition", "")
    assert "attachment" in cd.lower()
    assert r.data == (base / "file1.txt").read_bytes()


def test_drive_download_directory_as_zip(monkeypatch, tmp_path, client):
    setup_drive(monkeypatch, tmp_path)
    r = client.get("/drive/drive_download", query_string={"path": "dirA"})
    assert r.status_code == 200
    cd = r.headers.get("Content-Disposition", "")
    assert ".zip" in cd.lower()
    # Validate zip content
    zf = zipfile.ZipFile(io.BytesIO(r.data))
    names = sorted(zf.namelist())
    assert names == ["a.txt", "b.bin"]


def test_drive_download_bulk(monkeypatch, tmp_path, client):
    setup_drive(monkeypatch, tmp_path)
    data = {
        "selected_paths": [
            "file1.txt",
            "dirA",
        ]
    }
    r = client.post("/drive/drive_download_bulk", data=data)
    assert r.status_code == 200
    zf = zipfile.ZipFile(io.BytesIO(r.data))
    names = sorted(zf.namelist())
    # Bulk uses arcname relative to BASE_DRIVE, so entries include dir name
    assert names == ["dirA/a.txt", "dirA/b.bin", "file1.txt"]


def test_drive_preview_text_returns_content(monkeypatch, tmp_path, client):
    base = setup_drive(monkeypatch, tmp_path)
    r = client.get("/drive/drive_preview", query_string={"path": "file1.txt"})
    assert r.status_code == 200
    assert b"hello" in r.data


def test_drive_preview_image_returns_bytes(monkeypatch, tmp_path, client):
    setup_drive(monkeypatch, tmp_path)
    r = client.get("/drive/drive_preview", query_string={"path": "file2.jpg"})
    assert r.status_code == 200
    # some bytes returned
    assert len(r.data) > 0


def test_drive_preview_unsupported_media_returns_415(monkeypatch, tmp_path, client):
    base = setup_drive(monkeypatch, tmp_path)
    # create unsupported extension
    (base / "weird.xyz").write_bytes(b"X")
    r = client.get("/drive/drive_preview", query_string={"path": "weird.xyz"})
    assert r.status_code == 415


def test_drive_security_outside_base_forbidden(monkeypatch, tmp_path, client):
    setup_drive(monkeypatch, tmp_path)
    # Attempt traversal with percent-encoded slash (may be treated as literal string by Werkzeug)
    r1 = client.get("/drive/drive_download", query_string={"path": "..%2Fevil.txt"})
    assert r1.status_code in (403, 404)
    # Attempt traversal with decoded '../' which must be forbidden
    r3 = client.get("/drive/drive_download", query_string={"path": "../evil.txt"})
    assert r3.status_code == 403
    r4 = client.get("/drive/drive_preview", query_string={"path": "../evil.txt"})
    assert r4.status_code == 403
