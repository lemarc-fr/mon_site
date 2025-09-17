import os
import uuid
import subprocess
import logging
from datetime import datetime
from flask import Flask, render_template, abort, url_for, send_from_directory, request, redirect, flash
from markupsafe import Markup
import markdown
from flask_security import Security, SQLAlchemyUserDatastore, UserMixin, RoleMixin, login_required
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
import secrets


# Configuration de l'application
app = Flask(__name__)
app.config['SECRET_KEY'] = 'SECRET_KEY'
app.config['SECURITY_PASSWORD_SALT'] = 'SECURITY_PASSWORD_SALT'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site_scout.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'documents'

# Initialisation de la base de données
db = SQLAlchemy(app)

# Configuration des logs
logging.basicConfig(filename='site_scout.log', level=logging.INFO,
                    format='%(asctime)s %(levelname)s: %(message)s')

# Modèles pour Flask-Security
roles_users = db.Table('roles_users',
                       db.Column('user_id', db.Integer(), db.ForeignKey('user.id')),
                       db.Column('role_id', db.Integer(), db.ForeignKey('role.id')))


class Role(db.Model, RoleMixin):
    id = db.Column(db.Integer(), primary_key=True)
    name = db.Column(db.String(80), unique=True)
    description = db.Column(db.String(255))


class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True)
    password = db.Column(db.String(255))
    active = db.Column(db.Boolean())
    confirmed_at = db.Column(db.DateTime())
    fs_uniquifier = db.Column(db.String(255), unique=True, nullable=False)
    roles = db.relationship('Role', secondary=roles_users,
                            backref=db.backref('users', lazy='dynamic'))


# Setup Flask-Security
user_datastore = SQLAlchemyUserDatastore(db, User, Role)
security = Security(app, user_datastore)

# Initialisation de la base de données
with app.app_context():
    db.create_all()
    if not User.query.first():
        admin_user = user_datastore.create_user(
            email='marcbrunet92@gmail.com',
            password='1234',
            fs_uniquifier=uuid.uuid4().hex,
            active=True,
            confirmed_at=datetime.now()
        )
        admin_role = user_datastore.create_role(
            name='admin',
            description='Administrateur'
        )
        db.session.commit()
        user_datastore.add_role_to_user(admin_user, admin_role)
        db.session.commit()
        logging.info("Admin user created")

# Chemins des documents
DOCS_DIR = "documents"
PDF_DIR = os.path.join("static", "pdf")
os.makedirs(PDF_DIR, exist_ok=True)
os.makedirs(DOCS_DIR, exist_ok=True)

# Extensions supportées
SUPPORTED_EXT = (".docx", ".pdf", ".md")
ALLOWED_EXTENSIONS = SUPPORTED_EXT + ('.png', '.jpg', '.jpeg', '.gif')


def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in [ext[1:] for ext in ALLOWED_EXTENSIONS]


def convert_docx_to_pdf(docx_path, output_path):
    """Convertit un fichier docx en PDF avec LibreOffice."""
    logging.info(f"Conversion du fichier {docx_path}")
    try:
        subprocess.run([
            "libreoffice", "--headless", "--convert-to", "pdf",
            docx_path, "--outdir", output_path
        ], check=True)
        return True
    except subprocess.CalledProcessError as e:
        logging.error(f"Erreur conversion : {e}")
        return False


@app.route("/")
def index():
    """Liste les fichiers supportés dans /documents."""
    files = [f for f in os.listdir(DOCS_DIR) if f.endswith(SUPPORTED_EXT)]
    return render_template("index.html", files=files)


@app.route("/view/<path:filename>")
def view_file(filename):
    """Affiche un fichier .pdf, .md, ou .docx (converti en PDF)."""
    full_path = os.path.join(DOCS_DIR, filename)

    if not os.path.exists(full_path):
        abort(404, "Fichier non trouvé")

    ext = os.path.splitext(filename)[1].lower()

    if ext == ".pdf":
        return render_template("pdf_viewer.html", pdf_file=url_for('static', filename='../' + full_path))

    elif ext == ".docx":
        pdf_filename = filename.replace(".docx", ".pdf")
        pdf_path = os.path.join(PDF_DIR, pdf_filename)

        if (not os.path.exists(pdf_path) or
                os.path.getmtime(full_path) > os.path.getmtime(pdf_path)):
            success = convert_docx_to_pdf(full_path, PDF_DIR)
            if not success:
                abort(500, "Erreur de conversion en PDF")
        return render_template("pdf_viewer.html", pdf_file=url_for('static', filename='pdf/' + pdf_filename))

    elif ext == ".md":
        with open(full_path, "r", encoding="utf-8") as f:
            md_content = f.read()
            html_content = markdown.markdown(md_content)
            return render_template("markdown_viewer.html", html=Markup(html_content), filename=filename)

    return send_from_directory(DOCS_DIR, filename, as_attachment=True)


@app.route('/admin', methods=['GET', 'POST'])
@login_required
def admin():
    """Page d'administration pour uploader des fichiers et voir les logs"""
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('Aucun fichier sélectionné', 'error')
            return redirect(request.url)

        file = request.files['file']
        if file.filename == '':
            flash('Aucun fichier sélectionné', 'error')
            return redirect(request.url)

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(DOCS_DIR, filename))
            flash('Fichier uploadé avec succès', 'success')
            return redirect(url_for('admin'))
        else:
            flash('Type de fichier non autorisé', 'error')

    # Lire les logs
    try:
        with open('site_scout.log', 'r') as f:
            logs = f.readlines()
            logs = [log.strip() for log in logs[-100:]]  # Les 100 dernières lignes
    except FileNotFoundError:
        logs = ["Aucun log disponible"]

    # Liste des fichiers
    files = [f for f in os.listdir(DOCS_DIR) if f.endswith(SUPPORTED_EXT)]

    return render_template('admin.html', files=files, logs=logs, DOCS_DIR=DOCS_DIR)


if __name__ == "__main__":
    app.run(debug=True, port=5003)
