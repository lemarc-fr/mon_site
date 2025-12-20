from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_user, logout_user, login_required, current_user
from app.models.user import User
from app.models import db, Role
from authlib.integrations.flask_client import OAuth

auth_bp = Blueprint("auth", __name__,
                    template_folder="../templates/auth",
                    static_folder="../static/auth")


def get_oauth():
    oauth = OAuth(current_app)
    if not oauth._clients.get('google'):
        oauth.register(
            name='google',
            client_id=current_app.config.get('GOOGLE_CLIENT_ID', ''),
            client_secret=current_app.config.get('GOOGLE_CLIENT_SECRET', ''),
            server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
            client_kwargs={'scope': 'openid email profile'}
        )
    return oauth

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        remember = bool(request.form.get("remember"))

        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user, remember=remember)
            return redirect(url_for("main.index"))
        else:
            return render_template("login.html", error="Identifiants invalides.")

    return render_template("login.html")


@auth_bp.route('/login/google')
def login_google():
    oauth = get_oauth()
    redirect_uri = url_for('auth.google_callback', _external=True)
    current_app.auth_logger.debug(f"Redirect URI for Google OAuth: {redirect_uri}")
    return oauth.google.authorize_redirect(redirect_uri)

@auth_bp.route('/google/callback')
def google_callback():
    oauth = get_oauth()
    token = oauth.google.authorize_access_token()
    user_info = token.get('userinfo') or {}
    current_app.auth_logger.debug(f"Google user info: {user_info}")

    sub = user_info.get('sub')
    email = user_info.get('email')
    name = user_info.get('name') or (email.split('@')[0] if email else None)
    picture = user_info.get('picture')

    if not sub:
        return redirect(url_for('auth.login'))

    user = User.query.filter_by(oauth_provider='google', oauth_sub=sub).first()
    if not user:
        # Ensure username uniqueness
        base_username = name or f"google_{sub[:8]}"
        username = base_username
        i = 1
        while User.query.filter_by(username=username).first() is not None:
            username = f"{base_username}{i}"
            i += 1

        user = User(
            username=username,
            full_name=name,
            email=email,
            oauth_provider='google',
            oauth_sub=sub,
            avatar_url=picture
        )
        db.session.add(user)
        default_role = Role.query.filter_by(name="user").first()
        if default_role:
            user.roles.append(default_role)
        db.session.commit()
    else:
        # Backfill missing profile data if we have it
        updated = False
        if not user.full_name and name:
            user.full_name = name
            updated = True
        if not user.avatar_url and picture:
            user.avatar_url = picture
            updated = True
        if updated:
            db.session.commit()

    login_user(user, remember=True)
    return redirect(url_for('main.index'))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        full_name = request.form.get("full_name")

        if User.query.filter_by(username=username).first():
            return render_template("register.html", error="Nom déjà utilisé.")

        user = User(username=username, full_name=full_name)
        user.set_password(password)
        db.session.add(user)
        default_role = Role.query.filter_by(name="user").first()
        if default_role:
            user.roles.append(default_role)

        db.session.commit()
        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("main.index"))
