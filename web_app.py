import json
import time

from flask import Flask, render_template, request, jsonify
from flask_security import Security, SQLAlchemyUserDatastore, UserMixin, RoleMixin, login_required
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config['SECRET_KEY'] = 'super-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SECURITY_PASSWORD_SALT'] = 'super-secret-salt'
app.config['SECURITY_REGISTERABLE'] = False
app.config['SECURITY_SEND_REGISTER_EMAIL'] = False

db = SQLAlchemy(app)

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
    fs_uniquifier = db.Column(db.String(64), unique=True, nullable=False)  # Ajout du champ fs_uniquifier
    roles = db.relationship('Role', secondary=roles_users,
                            backref=db.backref('users', lazy='dynamic'))

user_datastore = SQLAlchemyUserDatastore(db, User, Role)
security = Security(app, user_datastore)

@app.before_request
def create_user():
    db.create_all()
    if not User.query.filter_by(email='admin@example.com').first():
        user_datastore.create_user(email='admin@example.com', password='password123')
    db.session.commit()

@app.route('/')
@login_required
def dashboard():
    with open('status.json', 'r') as file:
        computers = json.load(file)
    return render_template('dashboard.html', computers=computers)

@app.route('/update_truth', methods=['POST'])
@login_required
def update_truth():
    data = request.json
    with open('status.json', 'r') as file:
        computers = json.load(file)
    computer = next((c for c in computers if c["name"] == data["computer_name"]), None)
    if not computer:
        return jsonify({"msg": "Computer not found"}), 404
    computer["truth"] = data["truth"]
    with open('status.json', 'w') as file:
        json.dump(computers, file, indent=4)
    return jsonify({"msg": "Truth updated"}), 200

@app.route('/update_is_online', methods=['POST'])
@login_required
def update_is_online():
    data = request.json
    with open('status.json', 'r') as file:
        computers = json.load(file)
    computer = next((c for c in computers if c["name"] == data["computer_name"]), None)
    if not computer:
        return jsonify({"msg": "Computer not found"}), 404
    computer["is_online"] = data["is_online"]
    with open('status.json', 'w') as file:
        json.dump(computers, file, indent=4)
    return jsonify({"msg": "Is Online updated"}), 200

@app.route('/update_last_online', methods=['POST'])
@login_required
def update_last_online():
    data = request.json
    with open('status.json', 'r') as file:
        computers = json.load(file)
    computer = next((c for c in computers if c["name"] == data["computer_name"]), None)
    if not computer:
        return jsonify({"msg": "Computer not found"}), 404
    computer["last_online"] = time.asctime(time.gmtime())
    with open('status.json', 'w') as file:
        json.dump(computers, file, indent=4)
    return jsonify({"msg": "Last Online updated"}), 200

@app.route('/update_custom_last_online', methods=['POST'])
@login_required
def update_custom_last_online():
    data = request.json
    with open('status.json', 'r') as file:
        computers = json.load(file)
    computer = next((c for c in computers if c["name"] == data["computer_name"]), None)
    if not computer:
        return jsonify({"msg": "Computer not found"}), 404
    computer["last_online"] = data["last_online"]
    with open('status.json', 'w') as file:
        json.dump(computers, file, indent=4)
    return jsonify({"msg": "Custom Last Online updated"}), 200

@app.route('/refresh_status', methods=['GET'])
@login_required
def refresh_status():
    with open('status.json', 'r') as file:
        computers = json.load(file)
    return jsonify(computers)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)
