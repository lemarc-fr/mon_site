import requests
import hmac
import hashlib

def verify_freebox_app_token(APP_TOKEN, APP_ID, API_URL = "http://mafreebox.freebox.fr/api/v8/"):
    def generate_password(challenge, app_token):
        return hmac.new(app_token.encode(), challenge.encode(), hashlib.sha1).hexdigest()
    r = requests.get(f"{API_URL}login/")
    if r.status_code != 200:
        exit(1)
    challenge = r.json()["result"]["challenge"]
    password = generate_password(challenge, APP_TOKEN)
    session_payload = {
        "app_id": APP_ID,
        "password": password
    }
    login_response = requests.post(f"{API_URL}login/session/", json=session_payload)
    if login_response.status_code == 200 and login_response.json().get("success"):
        return "✅ Token valide. Session token :", login_response.json()["result"]["session_token"]
    else:
        return "❌ Token invalide ou refusé.", "Détail :", login_response.json()

if __name__ == "__main__":
    APP_ID = "tokamac.freebox.auth"
    APP_TOKEN = "h87JYwy3/YTaifyxHW6nokcG8F8s3nHJHTo49Yo83TOO3T0xsVBgf3djCyv1lblD"

    print(verify_freebox_app_token(APP_TOKEN, APP_ID))
