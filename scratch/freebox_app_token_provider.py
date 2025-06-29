import requests

# Configuration de l'application
API_URL = "http://mafreebox.freebox.fr/api/v8/"
APP_ID = "tokamac.freebox.auth"
APP_NAME = "Tokamac Freebox Auth"
APP_VERSION = "1.0"
DEVICE_NAME = "Raspberry Pi 5"

# Étape 1: Demander un app_token
register_payload = {
    "app_id": APP_ID,
    "app_name": APP_NAME,
    "app_version": APP_VERSION,
    "device_name": DEVICE_NAME
}

response = requests.post(f"{API_URL}login/authorize/", json=register_payload)
if response.status_code != 200:
    print("Erreur lors de la demande d'autorisation.")
    exit(1)

data = response.json()["result"]
track_id = data["track_id"]
app_token = data["app_token"]

# Afficher le token et demander à l'utilisateur d'autoriser
print(f"App Token obtenu : {app_token}")
print("Veuillez autoriser l'application sur l'écran de votre Freebox.")

# Vérifier l'état d'autorisation
import time
while True:
    track_response = requests.get(f"{API_URL}login/authorize/{track_id}")
    track_data = track_response.json()["result"]
    if track_data["status"] == "granted":
        print("Autorisation accordée !")
        break
    elif track_data["status"] == "denied":
        print("Autorisation refusée.")
        exit(1)
    else:
        print("En attente d'autorisation...")
        time.sleep(2)

# Le token d'application est maintenant prêt à être utilisé
print(f"Token d'application valide : {app_token}")
input()
#Paul
'''
https://6vjhhlug.fbxos.fr:9270/
Token d'application valide : itfJcrOZLR4n46wi3T8weVOY+vZmJjeLnmaGerm56QVIRL77mMA2U1LP0VR2woOo
'''
#Marc
'''
https://5ugaxg6e.fbxos.fr:32059/
Token d'application valide : h87JYwy3/YTaifyxHW6nokcG8F8s3nHJHTo49Yo83TOO3T0xsVBgf3djCyv1lblD
'''