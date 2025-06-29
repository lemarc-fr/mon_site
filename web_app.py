import logging
import time
import uuid
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from flask_security import Security, SQLAlchemyUserDatastore, UserMixin, RoleMixin, login_required
from flask_sqlalchemy import SQLAlchemy
import json

# Configuration de l'application
app = Flask(__name__)
app.config.update({
    'SECRET_KEY': 'super-secret-key',
    'SQLALCHEMY_DATABASE_URI': 'sqlite:///users.db',
    'SECURITY_PASSWORD_SALT': 'super-secret-salt',
    'SECURITY_REGISTERABLE': False,
    'SECURITY_SEND_REGISTER_EMAIL': False,
    'SQLALCHEMY_TRACK_MODIFICATIONS': False
})

# Initialisation de la base de données et du système de sécurité
db = SQLAlchemy(app)
logging.basicConfig(filename='log/app.log', level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s')

roles_users = db.Table('roles_users',
    db.Column('user_id', db.Integer(), db.ForeignKey('user.id')),
    db.Column('role_id', db.Integer(), db.ForeignKey('role.id'))
)

class Role(db.Model, RoleMixin):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True)
    description = db.Column(db.String(255))

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True)
    password = db.Column(db.String(255))
    active = db.Column(db.Boolean())
    confirmed_at = db.Column(db.DateTime())
    fs_uniquifier = db.Column(db.String(255), unique=True, nullable=False)
    roles = db.relationship('Role', secondary=roles_users, backref=db.backref('users', lazy='dynamic'))

user_datastore = SQLAlchemyUserDatastore(db, User, Role)
security = Security(app, user_datastore)

# Initialisation de l'utilisateur admin (une seule fois)
with app.app_context():
    db.create_all()
    if not User.query.first():
        admin_user = user_datastore.create_user(
            email='marcbrunet92@gmail.com',
            password='1234',
            fs_uniquifier=uuid.uuid4().hex,
            active=True,
            confirmed_at=datetime.utcnow()
        )
        admin_role = user_datastore.create_role(name='admin', description='Administrateur')
        db.session.commit()
        user_datastore.add_role_to_user(admin_user, admin_role)
        db.session.commit()
        logging.info("Admin user created")

# Lecture et écriture du fichier JSON
STATUS_FILE = 'json/status.json'

def read_status():
    with open(STATUS_FILE, 'r') as f:
        return json.load(f)

def write_status(data):
    with open(STATUS_FILE, 'w') as f:
        json.dump(data, f, indent=4)

# Routes
@app.route('/')
@login_required
def dashboard():
    computers = read_status()
    return render_template('dashboard.html', computers=computers)

@app.route('/update_field', methods=['POST'])
@login_required
def update_field():
    data = request.json
    field = data.get('field')
    value = data.get('value')
    name = data.get('computer_name')

    if field not in {"truth", "is_online", "last_online", "last_update"}:
        return jsonify({"msg": "Invalid field"}), 400

    computers = read_status()
    computer = next((c for c in computers if c["name"] == name), None)
    if not computer:
        return jsonify({"msg": "Computer not found"}), 404

    computer[field] = value
    write_status(computers)
    return jsonify({"msg": f"{field} updated"}), 200

@app.route('/refresh_status', methods=['GET'])
@login_required
def refresh_status():
    return jsonify(read_status())

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5010)
