import logging
import uuid
from datetime import datetime
from flask import Flask, render_template, request, jsonify
from flask_security import Security, SQLAlchemyUserDatastore, login_required
from utils.models import db, User, Role  # Modèles importés depuis utils/models.py
from utils.json_ops import load_status, save_status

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
STATUS_FILE = 'json/status.json'

# Initialisation de la base de données
db.init_app(app)

# Initialisation du système de sécurité
user_datastore = SQLAlchemyUserDatastore(db, User, Role)
security = Security(app, user_datastore)

# Configuration du logger
logging.basicConfig(filename='log/web.log', level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s')

# Initialisation de l'utilisateur admin (à faire une seule fois)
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

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5010)
