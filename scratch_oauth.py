from flask import Flask, redirect, url_for, session, jsonify
from authlib.integrations.flask_client import OAuth

app = Flask(__name__)
app.secret_key = 'your_secret_key_here'
app.config.update(
    SERVER_NAME="localhost:5000",
    SESSION_COOKIE_SAMESITE="Lax",
)
# Ces deux variables sont à mettre dans app/config.py pour y acceder avec : app.config['GOOGLE_CLIENT_ID'] et app.config['GOOGLE_CLIENT_SECRET']
GOOGLE_CLIENT_ID = '7529833414-fdds42568iqfro2ajef9vekoagn3k7ou.apps.googleusercontent.com'
GOOGLE_CLIENT_SECRET = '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'

oauth = OAuth(app)

google = oauth.register(
    name='google',
    client_id=GOOGLE_CLIENT_ID,
    client_secret=GOOGLE_CLIENT_SECRET,
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={
        'scope': 'openid email profile'
    },
)

@app.route('/')
def index():
    user = session.get('user')
    if user:
        return jsonify(user)
    return 'Hello! Log in with your Google account: <a href="/login">Log in</a>'

@app.route('/login')
def login():
    return google.authorize_redirect('http://localhost:5000/login/authorized')

@app.route('/login/authorized')
def authorized():
    token = google.authorize_access_token()
    user_info = token.get('userinfo')
    """
        {
              "at_hash": "D083zcljTSNcyVsyaErXNw",
              "aud": "7529833414-fdds42568iqfro2ajef9vekoagn3k7ou.apps.googleusercontent.com",
              "azp": "7529833414-fdds42568iqfro2ajef9vekoagn3k7ou.apps.googleusercontent.com",
              "email": "marcbrunet92@gmail.com",
              "email_verified": true,
              "exp": 1766139799,
              "family_name": "Brunet",
              "given_name": "Marc",
              "iat": 1766136199,
              "iss": "https://accounts.google.com",
              "name": "Marc Brunet",
              "nonce": "zz9IL5vODM5cO5OwrkKu",
              "picture": "https://lh3.googleusercontent.com/a/ACg8ocLMxtZBxxrR23uNSDs5N9ojGzxeOaI3awLBJkAk45iM_oIEcj2B=s96-c",
              "sub": "113844855071001890681"
        }
    """
    session['user'] = user_info
    return redirect(url_for('index'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True, port=5000, use_reloader=False)
