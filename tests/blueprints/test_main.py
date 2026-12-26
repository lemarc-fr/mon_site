import subprocess

from app import create_app


def test_about_page(client):
    resp = client.get("/about")
    assert resp.status_code == 200
    # Basic sanity check: page contains some HTML structure
    assert b"<html" in resp.data or b"<div" in resp.data


def test_index_with_git_monkeypatched(monkeypatch, client):
    # Monkeypatch subprocess.check_output used in app.routes.main.get_last_commit
    def fake_check_output(cmd, text=True):
        if "-C" in cmd:
            # Allow different paths for main repo and submodule call
            return (
                "def456|2025-02-02|Drive commit"
                if "app/static/drive/drive" in cmd
                else "abc123|2025-01-01|Test commit"
            )
        return "abc123|2025-01-01|Test commit"

    monkeypatch.setattr(subprocess, "check_output", fake_check_output)

    resp = client.get("/")
    assert resp.status_code == 200
    # The page should reference the fake commit message
    assert b"Test commit" in resp.data
    assert b"Drive commit" in resp.data


def test_rubiks_4x4_page(client):
    resp = client.get("/rubiks-4x4")
    assert resp.status_code == 200
    page = resp.data.decode()
    # Les trois formules de la méthode sont présentes
    assert "Dw R F' U R' F Dw'" in page
    assert "2R2 U2 2R2 Uw2 2R2 2U2" in page
    assert "2R2 B2 U2 2L U2 2R' U2 2R U2 F2 2R F2 2L' B2 2R2" in page


def test_index_links_rubiks_4x4(client):
    resp = client.get("/")
    assert b"/rubiks-4x4" in resp.data


def test_cache_cdn_des_fichiers_statiques(config_test):
    client = create_app({**config_test, "CACHE_CDN": True}).test_client()
    for url in ("/static/style.css", "/main/cube4.js"):
        assert "s-maxage" in client.get(url).headers["Cache-Control"]
    assert "s-maxage" not in client.get("/about").headers.get("Cache-Control", "")
    assert "s-maxage" not in client.get("/static/absent.css").headers.get("Cache-Control", "")
