from http import HTTPStatus

import pytest


# Helpers to mock OAuth client
class DummyGoogleClient:
    def __init__(self, authorize_redirect_url=None, userinfo=None):
        self._authorize_redirect_url = (
            authorize_redirect_url or "https://accounts.google.com/o/oauth2/v2/auth?test=1"
        )
        self._userinfo = userinfo or {}

    def authorize_redirect(self, redirect_uri):
        from flask import redirect

        # Simulate redirect to Google's consent page
        return redirect(self._authorize_redirect_url)

    def authorize_access_token(self):
        # Simulate the token structure returned by authlib, containing userinfo
        return {"userinfo": self._userinfo}


class DummyOAuth:
    def __init__(self, google_client: DummyGoogleClient):
        self.google = google_client
        self._clients = {"google": google_client}


@pytest.fixture
def mock_oauth(monkeypatch):
    from app.routes import auth as auth_module

    def _factory(userinfo=None, redirect_url=None):
        dummy = DummyOAuth(
            DummyGoogleClient(authorize_redirect_url=redirect_url, userinfo=userinfo)
        )
        monkeypatch.setattr(auth_module, "get_oauth", lambda: dummy)
        return dummy

    return _factory


def test_google_login_redirects_to_provider(client, mock_oauth):
    mock_oauth(redirect_url="https://accounts.google.com/mock-consent")
    resp = client.get("/auth/login/google", follow_redirects=False)
    assert resp.status_code in (301, 302)
    assert resp.headers.get("Location") == "https://accounts.google.com/mock-consent"


def test_google_callback_creates_and_logs_in_user(app_instance, client, mock_oauth):
    userinfo = {
        "sub": "sub-12345",
        "email": "user@example.com",
        "name": "User Example",
        "picture": "https://example.com/avatar.jpg",
    }
    mock_oauth(userinfo=userinfo)

    # Hit callback route to simulate provider redirect back
    resp = client.get("/auth/google/callback", follow_redirects=False)
    assert resp.status_code in (301, 302)
    assert resp.headers.get("Location", "").startswith("/")

    # Now access a protected route; should be logged in
    protected = client.get("/admin/ip")
    assert protected.status_code == HTTPStatus.OK

    # Verify user exists in DB
    from app.models.user import User

    with app_instance.app_context():
        u = User.query.filter_by(oauth_provider="google", oauth_sub="sub-12345").first()
        assert u is not None
        assert u.email == "user@example.com"
        assert u.username  # auto-generated username exists
