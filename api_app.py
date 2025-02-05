import asyncio
import datetime
import json
import asyncssh
import threading
import time
import os
from flask import Flask, request, jsonify
from flask_jwt_extended import JWTManager, create_access_token, jwt_required


app = Flask(__name__)
app.config["JWT_SECRET_KEY"] = "super-secret-key"
jwt = JWTManager(app)
DATA_PATH = os.path.abspath("data.json")

# Fonction pour ajouter un ordinateur à la liste
def load_computers(file_path):
    with open(file_path, 'r') as file:
        return json.load(file)

def save_computers(file_path, computers):
    with open(file_path, 'w') as file:
        json.dump(computers, file, indent=4)

async def check_if_online_async(computer):
    try:
        # Utiliser asyncio.wait_for pour définir un délai d'attente
        await asyncio.wait_for(
            asyncssh.connect(
                host=computer["host"],
                port=computer["port"],
                username=computer["username"],
                password=computer["password"],
                known_hosts=None  # Désactiver la vérification des clés pour les tests
            ),
            timeout=30  # Timeout en secondes
        )
        print(f"[SUCCESS] Connexion réussie à {computer['name']}")
        return True
    except asyncio.TimeoutError:
        print(f"[TIMEOUT] Connection timeout for {computer['name']} ({computer['host']})")
    except asyncssh.Error as e:
        print(f"[ERROR] SSH Error for {computer['name']} ({computer['host']}): {str(e)}")
    except Exception as e:
        print(f"[ERROR] Connection failed for {computer['name']} ({computer['host']}): {str(e)}")
    return False

# Mise à jour asynchrone de l'état des ordinateurs
async def update_computers_status_async():
    while True:
        computers = load_computers(DATA_PATH)
        tasks = []
        for computer in computers:
            tasks.append(check_if_online_async(computer))
        results = await asyncio.gather(*tasks)
        for i, computer in enumerate(computers):
            computer["last_update"] = datetime.datetime.now().strftime("%H:%M")
            if computer["truth"]:
                computer["is_online"] = results[i]
                if results[i]:
                    computer["last_online"] = time.asctime(time.gmtime())
            print(computer["truth"], computer["last_update"], computer["is_online"], computer["name"], computer["last_online"])
        save_computers(DATA_PATH, computers)
        await asyncio.sleep(60)  # Rafraîchir toutes les 30 secondes

# Lancer la boucle asynchrone dans un thread séparé
def start_async_loop(loop):
    asyncio.set_event_loop(loop)
    loop.run_until_complete(update_computers_status_async())

threading.Thread(target=start_async_loop, args=(asyncio.new_event_loop(),), daemon=True).start()
# Routes Flask
@app.route('/login', methods=['POST'])
def login():
    username = request.json.get("username")
    password = request.json.get("password")
    if username == "admin" and password == "password123":
        return jsonify(access_token=create_access_token(identity=username))
    return jsonify({"msg": "Invalid credentials"}), 401


@app.route('/computers', methods=['GET'])
@jwt_required()
def get_computers():
    computers = load_computers(DATA_PATH)
    # Créer une liste de dictionnaires avec seulement les informations pertinentes
    sanitized_computers = [
        {
            "name": computer["name"],
            "is_online": computer["is_online"],
            "last_online": computer["last_online"],
            "last_update" : computer["last_update"]
        }
        for computer in computers
    ]
    return jsonify(sanitized_computers)


@app.route('/actualise', methods=['POST'])
@jwt_required()
async def actualise_computers():
    computers = load_computers(DATA_PATH)
    # Forcer l'actualisation de l'état des ordinateurs (asynchrone)
    tasks = []
    for computer in computers:
        tasks.append(check_if_online_async(computer))

    results = await asyncio.gather(*tasks)
    for i, computer in enumerate(computers):
        computer["is_online"] = results[i]
    return jsonify({"msg": "Computers status updated"}), 200


@app.route('/command', methods=['POST'])
@jwt_required()
async def execute_command():
    computers = load_computers(DATA_PATH)
    data = request.json
    computer = next((c for c in computers if c["name"] == data["computer_name"]), None)
    if not computer:
        return jsonify({"msg": "Computer not found"}), 404

    try:
        async with asyncssh.connect(
            host=computer["host"],
            port=computer["port"],
            username=computer["username"],
            password=computer["password"],
            known_hosts=None
        ) as conn:
            result = await conn.run(data["command"], check=True)
            return jsonify({"output": result.stdout})
    except Exception as e:
        return jsonify({"msg": f"Error: {str(e)}"}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)

