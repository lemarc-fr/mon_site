import os
from pathlib import Path


def test_nasa_api_images_smoke(client):
    resp = client.get("/nasa/api/images")
    assert resp.status_code == 200
    data = resp.get_json()
    assert isinstance(data, list)
    if data:
        assert all(isinstance(x, str) for x in data)


def test_nasa_index_uses_img_dir_isolated(monkeypatch, tmp_path, client):
    # Prepare an isolated images directory
    img_dir = tmp_path / "images"
    img_dir.mkdir()
    # Create some dummy images
    for name in ("one.jpg", "two.png", "not_image.txt"):
        (img_dir / name).write_bytes(b"x")

    # Monkeypatch the blueprint constant to point to our tmp folder
    import app.routes.nasa_image_viewer as nv
    monkeypatch.setattr(nv, "IMG_DIR", str(img_dir))

    # The index should list only image files
    r = client.get("/nasa/")
    assert r.status_code == 200
    body = r.data
    assert b"one.jpg" in body
    assert b"two.png" in body
    assert b"not_image.txt" not in body

    # The API should return the same list of image filenames (sorted)
    r2 = client.get("/nasa/api/images")
    assert r2.status_code == 200
    data = r2.get_json()
    assert data == sorted(["one.jpg", "two.png"])