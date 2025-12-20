import subprocess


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
