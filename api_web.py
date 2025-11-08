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

from utils.get_ip import get_ip_from_mac_linux
from utils.models import db, User, Role
from utils.sendcommand import sendcommand  # syntaxe sendcommand(computer.name, commande) -> result
from utils.json_ops import load_status, save_status
from utils.time import get_time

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


async def fetch_screenshot_sftp(host, username, remote_path, local_path):
    import asyncssh
    logging.info(f"Starting SFTP transfer from {host}:{remote_path} to {local_path}")
    async with asyncssh.connect(host, username=username) as conn:
        async with conn.start_sftp_client() as sftp:
            await sftp.get(remote_path, local_path)
    logging.info("SFTP transfer completed")


@app.route('/api/actions', methods=['POST'])
@jwt_required()
def actions():
    from utils.get_ip import get_ip_from_mac_linux
    import time

    data = request.json
    computer_name = data.get("computer_name")
    action = data.get("action")
    msg = data.get("msg", None)

    if not computer_name or not action:
        return jsonify({"isSuccessful": False, "content": "Missing parameters"}), 400

    computers = load_status(STATUS_FILE)
    computer = next((c for c in computers if c["name"] == computer_name), None)
    if not computer:
        logging.warning(f"Computer {computer_name} not found")
        return jsonify({"isSuccessful": False, "content": "Computer not found"}), 404
    if not computer.get("is_online", False):
        logging.warning(f"Computer {computer_name} is offline")
        return jsonify({"isSuccessful": False, "content": "Computer is offline"}), 400

    try:
        # Pour Windows screenshot
        if action == "screenshot":
            logging.info(f"Starting screenshot process for {computer_name}")

            # Obtenir l'IP à partir de la MAC
            macs = [config.get("ethernet_mac"), config.get("wifi_mac")]
            for mac in macs:
                ip = get_ip_from_mac_linux(mac)
                if ip:
                    host_ip = ip
            if not host_ip:
                logging.error(f"Cannot resolve IP for {computer_name} ({mac})")
                return jsonify({"isSuccessful": False, "content": "Cannot resolve IP"}), 500
            logging.info(f"Resolved IP for {computer_name}: {host_ip}")

            # 1️⃣ Lancer la tâche planifiée
            logging.info("Running scheduled task CaptureEcran")
            sendcommand(computer_name, 'schtasks /Run /TN "CaptureEcran"')

            # 2️⃣ Attendre que le screenshot soit généré
            logging.info("Waiting 3 seconds for screenshot to be generated")
            time.sleep(3)

            # 3️⃣ Transfert SFTP
            remote_path = r"C:\Users\Public\screenshot.png"
            local_dir = "static/screenshots"
            os.makedirs(local_dir, exist_ok=True)
            timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
            safe_name = computer_name.replace(" ", "_")
            local_filename = f"{safe_name}_{timestamp}.png"
            local_path = os.path.join(local_dir, local_filename)
            logging.info(f"Fetching screenshot from {computer_name} ({host_ip}) to {local_path}")

            # Utiliser IP pour la connexion SSH/SFTP
            import asyncio
            async def fetch():
                import asyncssh
                async with asyncssh.connect(host_ip, username=computer["username"], password=computer["password"], port=computer.get("port",22)) as conn:
                    async with conn.start_sftp_client() as sftp:
                        await sftp.get(remote_path, local_path)
                        logging.info("SFTP transfer completed")
            asyncio.run(fetch())

            # 4️⃣ Mise à jour status.json
            computer['last_screenshot'] = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
            computer['screenshot'] = url_for('static', filename=f"screenshots/{local_filename}", _external=True)
            save_status(computers, STATUS_FILE)
            logging.info(f"Screenshot saved and status.json updated: {computer['screenshot']}")

            return jsonify({
                "isSuccessful": True,
                "result_type": "image",
                "content": computer['screenshot']
            })

        else:
            # autres actions Windows...
            logging.info(f"Executing other action {action} on {computer_name}")
            action_commands = {
                "cpu_usage": "wmic cpu get loadpercentage",
                "ram_usage": "wmic OS get FreePhysicalMemory,TotalVisibleMemorySize /Value",
                "restart": "shutdown /r /t 0",
                "lock": "rundll32.exe user32.dll,LockWorkStation",
                "power": "shutdown /s /t 0",
                "message": f'msg * "{msg}"' if msg else None
            }
            command = action_commands.get(action)
            if not command:
                return jsonify({"isSuccessful": False, "content": "Unknown action"}), 400
            result = sendcommand(computer_name, command)
            return jsonify({"isSuccessful": True, "result_type": "text", "content": str(result)})

    except Exception as e:
        logging.exception(f"Failed to perform action {action} on {computer_name}")
        return jsonify({"isSuccessful": False, "content": str(e)}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5010)
