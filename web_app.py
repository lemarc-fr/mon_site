import logging
import uuid
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from flask_jwt_extended import JWTManager, create_access_token, jwt_required
from flask_security import Security, SQLAlchemyUserDatastore, login_required
from flask_security.utils import verify_password
from utils.models import db, User, Role
from utils.json_ops import load_status, save_status, load_config
from utils.sendcommand import send_command
import asyncio
from utils.get_ip import get_ip_from_mac_linux

# Configuration de l'application
app = Flask(__name__)
app.config.update({
    'SECRET_KEY': 'super-secret-key',
    'SQLALCHEMY_DATABASE_URI': 'sqlite:///users.db',
    'SECURITY_PASSWORD_SALT': 'super-secret-salt',
    'SECURITY_REGISTERABLE': False,
    'SECURITY_SEND_REGISTER_EMAIL': False,
    'SQLALCHEMY_TRACK_MODIFICATIONS': False,
    'JWT_SECRET_KEY': 'super-secret-key'
    })
STATUS_FILE = 'json/status.json'

logging.basicConfig(filename='log/web.log', level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s')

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
        logging.info("Admin user created")

# Routes
@app.route('/')
@login_required
def dashboard():
    computers = load_status(STATUS_FILE)
    logging.info("someone has read computers")
    return render_template('dashboard.html', computers=computers)

@app.route('/update_field', methods=['POST'])
@login_required
def update_field():
    data = request.json
    field = data.get('field')
    value = data.get('value')
    name = data.get('computer_name')
    logging.info(f"field update {field}, value {value}, computer {name}")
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

# Routes Flask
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

@app.route('/api/send_command', methods=['POST'])
@jwt_required()
def api_send_command():
    data = request.json
    name = data.get("name")
    command = data.get("command")

    if not name or not command:
        return jsonify({"msg": "Missing parameters"}), 400

    status = load_status(STATUS_FILE)
    config = load_config('json/config.json')

    computer_status = next((c for c in status if c["name"] == name), None)
    computer_config = next((c for c in config if c["name"] == name), None)

    if not computer_status or not computer_config:
        return jsonify({"msg": "Computer not found"}), 404

    if not computer_status["is_online"]:
        logging.warning(f"❌ Tentative d'envoi de commande à un PC hors ligne : {name}")
        return jsonify({"msg": "Computer is offline"}), 403

    ip = get_ip_from_mac_linux(computer_config.get("ethernet_mac")) or \
         get_ip_from_mac_linux(computer_config.get("wifi_mac"))

    if not ip:
        return jsonify({"msg": "IP address not found"}), 404

    result = asyncio.run(send_command(
        ip,
        computer_config["port"],
        computer_config["username"],
        computer_config["password"],
        command
    ))

    return jsonify(result)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5010)
