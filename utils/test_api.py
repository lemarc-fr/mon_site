import requests

# URL de base de votre API
BASE_URL = "https://api.tokamac.com"

# Credentials pour le login
USERNAME = "admin"
PASSWORD = "password123"

def test_login():
    """Test de l'endpoint /login"""
    url = f"{BASE_URL}/login"
    payload = {"username": USERNAME, "password": PASSWORD}
    response = requests.post(url, json=payload)

    if response.status_code == 200:
        print("Login réussi : ", response.json())
        return response.json()["access_token"]
    else:
        print("Erreur lors de la connexion : ", response.json())
        return None

def test_get_computers(token):
    """Test de l'endpoint /computers"""
    url = f"{BASE_URL}/computers"
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(url, headers=headers)

    if response.status_code == 200:
        print("Liste des ordinateurs :")
        for computer in response.json():
            print(computer)
    else:
        print("Erreur lors de la récupération des ordinateurs : ", response.json())

def test_actualise_computers(token):
    """Test de l'endpoint /actualise"""
    url = f"{BASE_URL}/actualise"
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.post(url, headers=headers)

    if response.status_code == 200:
        print("Actualisation des états réussie : ", response.json())
    else:
        print("Erreur lors de l'actualisation des états : ", response.json())

def test_command(token):
    """Test de l'endpoint /command"""
    url = f"{BASE_URL}/command"
    headers = {"Authorization": f"Bearer {token}"}
    payload = {
        "computer_name": "Marc PC",  # Remplacez par le nom d'un ordinateur existant
        "command": "msg * test"  # Exemple de commande (à adapter selon votre contexte)
    }
    response = requests.post(url, json=payload, headers=headers)

    if response.status_code == 200:
        print("Commande exécutée avec succès : ", response.json())
    else:
        print("Erreur lors de l'exécution de la commande : ", response.json())

if __name__ == "__main__":
    print("### Test de l'API ###")

    # Étape 1 : Connexion pour obtenir un token JWT
    token = test_login()
    if not token:
        print("Échec de connexion, arrêt des tests.")
        exit()

    # Étape 2 : Récupération de la liste des ordinateurs
    test_get_computers(token)

    # Étape 3 : Actualisation des états des ordinateurs
    test_actualise_computers(token)

    # Étape 4 : Exécution d'une commande sur un ordinateur
    test_command(token)
