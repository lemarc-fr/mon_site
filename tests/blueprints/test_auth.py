from conftest import MOT_DE_PASSE_ADMIN

from app.models.user import User


def test_auth_login_get(client):
    resp = client.get("/auth/login")
    assert resp.status_code == 200


def test_auth_login_success_sets_session_and_redirects(client):
    # Do not follow redirect to avoid hitting index (which calls git)
    form = {"username": "Marc", "password": MOT_DE_PASSE_ADMIN}
    resp = client.post("/auth/login", data=form, follow_redirects=False)
    assert resp.status_code in (301, 302)
    # Should redirect to main.index ("/")
    assert "/" in resp.headers.get("Location", "")


def test_auth_login_failed_shows_error(client):
    form = {"username": "Marc", "password": "wrong"}
    resp = client.post("/auth/login", data=form)
    assert resp.status_code == 200
    assert b"Identifiants invalides" in resp.data


def test_auth_login_with_remember_sets_cookie(client):
    form = {"username": "Marc", "password": MOT_DE_PASSE_ADMIN, "remember": "y"}
    resp = client.post("/auth/login", data=form, follow_redirects=False)
    assert resp.status_code in (301, 302)
    # Flask-Login sets a remember cookie (usually named 'remember_token')
    set_cookie = resp.headers.get("Set-Cookie", "")
    assert "remember" in set_cookie.lower()


def test_login_required_redirects_to_login_when_unauthenticated(client):
    # '/admin/ip' is protected by @login_required
    resp = client.get("/admin/ip", follow_redirects=False)
    assert resp.status_code in (301, 302)
    # Redirect to login with next parameter
    location = resp.headers.get("Location", "")
    assert location.startswith("/auth/login")
    assert "next=" in location


def test_logout_redirects_and_protects_again(client):
    # Login first
    login = client.post(
        "/auth/login",
        data={"username": "Marc", "password": MOT_DE_PASSE_ADMIN},
        follow_redirects=False,
    )
    assert login.status_code in (301, 302)

    # Then logout
    out = client.get("/auth/logout", follow_redirects=False)
    assert out.status_code in (301, 302)

    # Access protected route again should redirect to login
    resp = client.get("/admin/ip", follow_redirects=False)
    assert resp.status_code in (301, 302)
    assert resp.headers.get("Location", "").startswith("/auth/login")


def test_registration_creates_user_and_assigns_default_role(app_instance, client):
    new_username = "alice"
    # Register new user
    r = client.post(
        "/auth/register", data={"username": new_username, "password": "pw"}, follow_redirects=False
    )
    assert r.status_code in (301, 302)
    assert r.headers.get("Location", "").startswith("/auth/login")

    # Verify in DB and has default 'user' role
    with app_instance.app_context():
        u = User.query.filter_by(username=new_username).first()
        assert u is not None
        assert u.has_role("user")


def test_registration_duplicate_username_shows_error(app_instance, client):
    # Seed user exists: 'Marc'
    r = client.post("/auth/register", data={"username": "Marc", "password": "any"})
    assert r.status_code == 200
    assert (
        b"Nom d\xe9j\xe0 utilis\xe9" in r.data or b"Nom d\xc3\xa9j\xc3\xa0 utilis\xc3\xa9" in r.data
    )
