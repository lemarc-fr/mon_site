import asyncio
import logging
import os
import time
import uuid
from datetime import datetime

import asyncssh
from flask import Flask, render_template, request, jsonify, url_for
from flask_jwt_extended import JWTManager, create_access_token, jwt_required
from flask_security import Security, SQLAlchemyUserDatastore, login_required
from flask_security.utils import verify_password

from .utils.get_ip import get_ip_from_mac_linux
from .utils.models import db, User, Role
from .utils.json_ops import load_status, save_status
from .utils.time import get_time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
LOG_DIR = os.path.join(BASE_DIR, "log")
os.makedirs(INSTANCE_DIR, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

# Configuration de l'application
app = Flask(__name__, instance_path=INSTANCE_DIR)
app.config.update({
    'SECRET_KEY': 'super-secret-key',
    'SQLALCHEMY_DATABASE_URI': 'sqlite:///' + os.path.join(INSTANCE_DIR, 'users.db'),
    'SECURITY_PASSWORD_SALT': 'super-secret-salt',
    'SECURITY_REGISTERABLE': False,
    'SECURITY_SEND_REGISTER_EMAIL': False,
    'SQLALCHEMY_TRACK_MODIFICATIONS': False,
    'JWT_SECRET_KEY': 'super-secret-key'
    })
STATUS_FILE = os.path.join(BASE_DIR, 'json', 'status.json')

# Logger dédié : le processus est partagé avec mon_site, on ne touche pas au logger racine
logger = logging.getLogger("mon_api.web")
logger.setLevel(logging.INFO)
logger.propagate = False
_handler = logging.FileHandler(os.path.join(LOG_DIR, 'web.log'), encoding='utf-8')
_handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s: %(message)s'))
logger.addHandler(_handler)

jwt = JWTManager(app)

db.init_app(app)
user_datastore = SQLAlchemyUserDatastore(db, User, Role)
security = Security(app, user_datastore)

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
        logger.info("Admin user created")

# Routes
@app.route('/')
@login_required
def dashboard():
    computers = load_status(STATUS_FILE)
    logger.info("someone has read computers")
    return render_template('dashboard.html', computers=computers)

@app.route('/update_field', methods=['POST'])
@login_required
def update_field():
    data = request.json
    field = data.get('field')
    value = data.get('value')
    name = data.get('computer_name')
    logger.info(f"field update {field}, value {value}, computer {name}")
    if field not in {"truth", "is_online", "last_online", "last_update"}:
        return jsonify({"msg": "Invalid field"}), 400
    computers = load_status(STATUS_FILE)
    computer = next((c for c in computers if c["name"] == name), None)
    if not computer:
        return jsonify({"msg": "Computer not found"}), 404
    computer[field] = value
    save_status(computers, STATUS_FILE)
    return jsonify({"msg": f"{field} updated"}), 200

@app.route('/refresh_status', methods=['GET'])
@login_required
def refresh_status():
    return jsonify(load_status(STATUS_FILE))

@app.route('/api/login', methods=['POST'])
def login():
    username = request.json.get("username")
    password = request.json.get("password")

    user = User.query.filter_by(email=username).first()
    if user and verify_password(password, user.password):
        access_token = create_access_token(identity=username)
        return jsonify(access_token=access_token)
    else:
        return jsonify({"msg": "Invalid credentials"}), 401

@app.route('/api/computers', methods=['GET'])
@jwt_required()
def get_computers():
    status = load_status(STATUS_FILE)
    # Créer une liste de dictionnaires avec seulement les informations pertinentes
    sanitized_computers = [
        {
            "name": computer["name"],
            "is_online": computer["is_online"],
            "last_online": computer["last_online"],
            "last_update" : computer["last_update"]
        }
        for computer in status
    ]
    return jsonify(sanitized_computers)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5010)
