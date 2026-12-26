# Mon Site

Site web personnel de Marc Brunet, développé avec Flask. Il regroupe plusieurs fonctionnalités : galerie d'images NASA, suivi de satellites en temps réel, explorateur de fichiers, analyse de conversations WhatsApp, sondages, et gestion des utilisateurs avec authentification OAuth.

---

## Table des matières

- [Architecture](#architecture)
- [Projets intégrés](#projets-intégrés)
- [Fonctionnalités](#fonctionnalités)
- [Installation](#installation)
- [Déploiement](#déploiement)
- [Tests](#tests)
- [Structure des fichiers](#structure-des-fichiers)

---

## Architecture

```
mon_site/
├── app/                        # Application Flask principale
│   ├── __init__.py             # Factory applicative (blueprints, DB, logs, threads)
│   ├── config.py               # Clés API, URIs de base de données, IDs satellites
│   ├── models/                 # Modèles SQLAlchemy
│   │   ├── __init__.py
│   │   ├── user.py
│   │   ├── roles.py
│   │   └── whatsapp_model.py
│   ├── routes/                 # Blueprints Flask (une feature = un blueprint)
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── admin.py
│   │   ├── base.py
│   │   ├── drive.py
│   │   ├── external.py
│   │   ├── film_stream.py
│   │   ├── main.py
│   │   ├── nasa_image_viewer.py
│   │   ├── plan_de_classe.py
│   │   ├── resultats_sondage.py
│   │   ├── sat_tracker.py
│   │   └── whatsapp.py
│   ├── static/                 # Assets statiques (CSS, JS, images)
│   │   ├── style.css
│   │   ├── favicon.ico
│   │   ├── opengraph.jpg
│   │   ├── main/about.md
│   │   ├── nasa_image_viewer/images/
│   │   ├── sat_tracker/js/sat_tracker.js
│   │   ├── plan_de_classe/
│   │   ├── film_stream/        # CSS/JS + video/ (films encodés, non versionnés)
│   │   └── resultats_sondage/
│   ├── templates/              # Templates Jinja2
│   │   ├── base.html
│   │   ├── base/
│   │   ├── main/
│   │   ├── auth/
│   │   ├── admin/
│   │   ├── nasa_image_viewer/
│   │   ├── sat_tracker/
│   │   ├── drive/
│   │   ├── whatsapp/
│   │   ├── plan_de_classe/
│   │   ├── film_stream/
│   │   └── resultats_sondage/
│   └── utils/                  # Logique métier (stats WhatsApp, plan de classe, base film_stream)
├── tests/                      # Suite de tests pytest
│   ├── conftest.py
│   └── blueprints/
├── dev_utils/                  # Outils de développement
├── systemd/                    # Config serveur (Gunicorn + Nginx)
├── .github/workflows/          # CI/CD GitHub Actions
├── mon_api/                    # Ancienne application api.lemarc.fr (désactivée, conservée)
├── bin/                        # Scripts (build webpack, encodage des films)
├── docs/                       # Notes de développement
├── wgsi.py                     # Point d'entrée WSGI (lemarc.fr)
├── requirements.txt
├── ruff.toml
└── pytest.ini
```

### Projets intégrés

Les anciens dépôts ont été fusionnés ici avec leur historique Git :

- **Plan_de_Classe** → blueprint `/plan_de_classe` (`app/routes/plan_de_classe.py`, logique dans `app/utils/plan_de_classe/`).
- **film_stream** → blueprint `/stream` (`app/routes/film_stream.py`) ; `stream.lemarc.fr` redirige vers `lemarc.fr/stream`.
- **mon_api** → application Flask dans `mon_api/`, **désactivée** : `wgsi.py` ne la charge plus et Nginx répond 410 sur `api.lemarc.fr`.

Le dépôt `Drive` reste séparé et est inclus comme submodule dans `app/static/drive/drive`.

L'ensemble tourne dans **un seul service systemd** (`systemd/mon_site.service`), derrière **une seule configuration Nginx** (`systemd/nginx.conf.part`), et se déploie avec **un seul workflow** (`.github/workflows/deploy.yml`).

### Fonctionnement global

- **Flask** sert les pages HTML via des blueprints indépendants.
- **SQLAlchemy + SQLite** gèrent la persistance (utilisateurs, rôles, historique WhatsApp).
- **Flask-Login** et **Authlib** (Google OAuth) gèrent l'authentification.
- Deux **threads de fond** (démarrés au lancement) téléchargent périodiquement les images NASA (APOD + Earth) et les données TLE satellites.
- Le **thème clair/sombre** est géré côté client via `localStorage` + attribut `data-bs-theme` (et classe `dark-mode` pour la page Fourier).
- **Design** : une seule feuille `app/static/style.css` (palette gris + accent bleu, polices Inter et Newsreader, libellés en petites capitales, séparateurs en traits fins). La navigation est déclarée dans `app/routes/base.py` (`NAVIGATION`).

---

## Fonctionnalités

### 🏠 Page d'accueil (`/`)
Affiche les derniers commits Git du dépôt (via `subprocess`) et le calendrier GitHub de l'auteur.

### 👤 Authentification (`/login`, `/register`, `/logout`)
- Connexion locale avec mot de passe haché (bcrypt).
- Connexion via **Google OAuth** (Authlib) avec création automatique de compte.
- Système de rôles (`admin` / `user`) géré via une table d'association.

### 🔭 Galerie NASA (`/nasa`)
- Téléchargement automatique toutes les 30 minutes :
  - **APOD** (Astronomy Picture of the Day) via l'API NASA.
  - **Earth Imagery** (vue satellite de Paris) via l'API NASA.
- Galerie avec lightbox, recherche par nom, filtre APOD/Earth, rechargement dynamique (fetch API).
- Thème clair/sombre pleinement pris en charge.

### 🛰️ Suivi de satellites (`/sat`)
- Suivi en temps réel de l'ISS et de Hubble.
- Données **TLE** récupérées depuis CelesTrak, avec TLE de secours embarqués.
- Carte interactive **Leaflet.js** avec trajectoires passées/futures et terminateur jour/nuit.
- Propagation orbitale côté client via **satellite.js** (SGP4).

### 📁 Explorateur de fichiers (`/drive`)
- Navigation dans les fichiers du serveur avec protection contre le path traversal.
- Prévisualisation : texte, images, PDF.
- Téléchargement unitaire ou en bulk (ZIP).

### ∑ Maths (`/maths`)
- **Équations différentielles** (`/maths/equations_differentielles`) : on saisit la solution générale d'une équation du premier ordre (constante `A`) ou du second ordre (constantes `A` et `B`) ; la page trace la famille de solutions pour une plage de valeurs des constantes, et une solution particulière réglable. Au second ordre, un plan (A, B) range les solutions (un point = une courbe, point orange à faire glisser) et la solution particulière montre y(x₀) et sa tangente y′(x₀). Les expressions sont analysées par une liste blanche sur l'AST (`app/utils/edo.py`), sans `eval`.
- **Épicycles de Fourier** (`/maths/fourier`, ancienne URL `/Art_Fourier` redirigée) : bundle webpack `webpack_src/myFourierEpicycles`.
- **Figure GeoGebra** (`/maths/geogebra`).

### 💬 Analyse WhatsApp (`/whatsapp`)
- Import d'une archive ZIP d'exportation WhatsApp.
- Analyse statistique (messages par auteur, fréquence, nuage de mots…) via pandas/matplotlib.
- Protection par mot de passe des statistiques générées.

### 📊 Résultats de sondage (`/sondage`)
Affichage de graphiques PNG prégénérés issus d'un sondage.

### 🪑 Plan de classe (`/plan_de_classe`)
- Éditeur d'élèves et de contraintes (pas à côté, pas ensemble, rang, colonne, voisinage).
- Détection des contraintes incompatibles, optimisation par recuit simulé et rendu JPEG du plan.
- CLI : `python -m app.utils.plan_de_classe.main [eleves.json]` (sortie dans `output/`).

### 🎬 Stream (`/stream`)
- Catalogue de films (10 emplacements) et lecture avec Video.js, sous-titres VTT.
- Administration (`/stream/admin`, token `FILM_STREAM_ADMIN_TOKEN`) : ajout d'un film depuis un fichier du serveur, encodage H.264/AAC en arrière-plan par `bin/change_film.sh` (ffmpeg), archivage dans `~/Film`.
- Vidéos dans `app/static/film_stream/video/`, servies directement par Nginx en production.

### 🖥️ mon_api (`api.lemarc.fr`) — désactivé
Le code (tableau de bord des ordinateurs, API JWT, surveillance arp-scan + SSH) reste dans `mon_api/`, mais il n'est plus chargé par `wgsi.py` ; `api.lemarc.fr` répond 410.

### 🛠️ Administration (`/admin`)
- Tableau de bord avec compteurs (utilisateurs, images).
- Visualisation des logs applicatifs (100 Ko max par fichier).
- Accès restreint aux administrateurs.

---

## Installation

```bash
# Cloner le dépôt
git clone https://github.com/marcbrunet92/mon_site.git
cd mon_site

# Créer un environnement virtuel et installer les dépendances
python -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

# Lancer en développement (http://localhost:5000)
python wgsi.py
```

### Variables d'environnement / configuration

Aucun secret n'est dans le dépôt. Copier `.env.example` en `.env` (ignoré par git) ; chaque variable y est décrite. Tout est facultatif en local : sans `DATABASE_URL`, le site utilise SQLite, et sans `R2_*`, le disque.

---

## Déploiement

### Vercel

`vercel.json` lance `bin/vercel-build.sh` (webpack, tables de la base), puis Vercel sert `wsgi.py` dans une fonction Python.

- **Base** : Neon (Postgres), par `DATABASE_URL`.
- **Drive et films** : bucket privé Cloudflare R2 (`drive/`, `films/`). Le navigateur lit et envoie les fichiers directement, par des liens signés de 6 h.
- **Limites de R2** : R2 n'a pas de plafond de dépense. Le site refuse donc les envois qui feraient dépasser `R2_QUOTA_GO` (9 Go par défaut, 10 Go gratuits). Les fichiers ajoutés depuis le tableau de bord Cloudflare échappent à ce contrôle.
- **Films** : encoder sur son ordinateur avec `VIDEO_DIR=. ARCHIVE_DIR=./archive bash bin/change_film.sh 1 film.mkv`, puis envoyer le MP4 et le VTT depuis `/stream/admin`.
- **Journaux** : onglet Logs du projet Vercel.

```bash
vercel deploy          # aperçu
vercel deploy --prod   # production
```

Pour copier les données du Raspberry Pi (à lancer sur le Pi, avec `DATABASE_URL` et `R2_*` dans `.env`) :

```bash
python bin/migrer_donnees.py --simuler
python bin/migrer_donnees.py
```

### Raspberry Pi


Le site est déployé sur un **Raspberry Pi** via GitHub Actions (déclenchement manuel `.github/workflows/deploy.yml`) :

1. Connexion SSH au serveur.
2. Pull du code, synchronisation des dépendances pip.
3. Redémarrage du service systemd `mon_site`.
4. Vérification de santé HTTP.

**Serveur** : un seul Gunicorn (4 workers × 2 threads, port 5000) derrière **Nginx** (HTTPS/TLS 1.2+, reverse proxy) pour `lemarc.fr`, `stream.lemarc.fr` (redirection) et `api.lemarc.fr` (désactivé, 410).

### Migration depuis les anciens services (une seule fois, sur le Pi)

```bash
# 1. Arrêter les anciens services
sudo systemctl disable --now film_stream plan_de_classe api_app api_web

# 2. Lancer le workflow de déploiement (code + dépendances), puis déplacer les données
cd /home/Marc/Web/mon_site
mv ../film_stream/films.db app/instance/films.db
mkdir -p app/static/film_stream/video && mv ../film_stream/video/* app/static/film_stream/video/
mkdir -p mon_api/instance && cp ../mon_api/instance/users.db mon_api/instance/

# 3. Installer le service et la configuration Nginx communs
sudo cp systemd/mon_site.service /etc/systemd/system/ && sudo systemctl daemon-reload
sudo certbot certonly --nginx --expand -d lemarc.fr -d stream.lemarc.fr -d api.lemarc.fr
# remplacer les anciens blocs Nginx (film_stream, plan de classe, mon_api) par systemd/nginx.conf.part
sudo nginx -t && sudo systemctl reload nginx
sudo systemctl restart mon_site
```

---

## Tests

```bash
pytest
```

Les tests utilisent une base SQLite temporaire et un répertoire de logs isolé (fixtures dans `tests/conftest.py`).

---

## Structure des fichiers

### Application principale

| Fichier | Description |
|---|---|
| `wgsi.py` | Ancien nom de `wsgi.py`, gardé pour Gunicorn sur le Pi ; serveur de dev sur `0.0.0.0:5000`. |
| `app/__init__.py` | Factory Flask : initialise DB, login manager, blueprints, logs et threads de fond. |
| `app/config.py` | Configuration centralisée : clés API, URIs, IDs satellites ISS et Hubble. |

### Modèles

| Fichier | Description |
|---|---|
| `app/models/__init__.py` | Initialisation SQLAlchemy et ré-export des modèles. |
| `app/models/user.py` | Modèle utilisateur avec bcrypt, Flask-Login, OAuth (email/sub) et rôles. |
| `app/models/roles.py` | Modèle `Role` et table d'association `user_roles` pour le contrôle d'accès. |
| `app/models/whatsapp_model.py` | Modèle `WhatsappUpload` stockant les métadonnées des analyses WhatsApp. |

### Routes (Blueprints)

| Fichier | Description |
|---|---|
| `app/routes/__init__.py` | Exports de tous les blueprints et des fonctions de fetch périodique. |
| `app/routes/base.py` | Filtres Jinja2 (markdown, icônes), gestionnaires d'erreurs 401/404 et génération du menu navbar. |
| `app/routes/main.py` | Page d'accueil (sommaire + derniers commits git), À propos, ASCII, politiques de confidentialité `/app` et `/loup` (hors navigation). |
| `app/routes/maths.py` | Pages de maths : sommaire, équations différentielles (+ API `/maths/api/edo`), Fourier, GeoGebra. |
| `app/routes/auth.py` | Authentification locale (bcrypt) et Google OAuth avec création automatique d'utilisateur. |
| `app/routes/admin.py` | Dashboard admin (compteurs) et visionneuse de logs avec limite 100 Ko. |
| `app/routes/nasa_image_viewer.py` | Récupération APOD/Earth NASA, stockage local, routes galerie et API JSON. |
| `app/routes/sat_tracker.py` | Données TLE CelesTrak pour ISS et Hubble avec TLE de secours embarqués. |
| `app/routes/drive.py` | Explorateur de fichiers sécurisé (anti path traversal), prévisualisation et téléchargement ZIP. |
| `app/routes/whatsapp.py` | Import ZIP WhatsApp, analyse statistique et affichage protégé par mot de passe. |
| `app/routes/resultats_sondage.py` | Affichage des images PNG de résultats de sondage depuis le dossier static. |
| `app/routes/external.py` | Redirections vers des URLs externes (site de Damien, cours Python). |
| `app/routes/plan_de_classe.py` | Générateur de plan de classe : frontend et API JSON (validation pydantic). |
| `app/routes/film_stream.py` | Catalogue, lecture et administration des films (token admin, encodage en thread). |

### Logique métier

| Fichier | Description |
|---|---|
| `app/utils/plan_de_classe/` | Salle (`layout`), contraintes, solveur (recuit simulé), rendu JPEG, export JSON et CLI (`main`). |
| `app/utils/stockage.py` | Fichiers du drive et des films : disque local ou Cloudflare R2, quota, ZIP en continu. |
| `app/models/film.py` | Modèle `Film` (`films.db` en local, base principale sur Vercel). |
| `app/utils/stats_final.py` | Analyse statistique des conversations WhatsApp (graphiques aux couleurs du site). |
| `app/utils/edo.py` | Analyse sûre des expressions (liste blanche AST) et calcul des familles de solutions. |

### mon_api (désactivé)

| Fichier | Description |
|---|---|
| `mon_api/api_web.py` | Application Flask : tableau de bord (Flask-Security), API JWT, base `mon_api/instance/users.db`. |
| `mon_api/api_app.py` | Boucle de surveillance des ordinateurs (`start_monitor`), un seul worker à la fois (verrou `fcntl`). |
| `mon_api/json/` | Configuration des ordinateurs et état courant (`status.json`). |

### Templates

| Fichier | Description |
|---|---|
| `app/templates/base.html` | Template de base principal avec navbar, bouton thème clair/sombre et persistance localStorage. |
| `app/templates/nasa_image_viewer/base_nasa.html` | Template de base de la galerie NASA, avec le même système de thème que `base.html`. |
| `app/templates/nasa_image_viewer/index_nasa.html` | Galerie NASA : grille d'images, lightbox, recherche, filtre APOD/Earth, rechargement API. |
| `app/templates/main/index.html` | Page d'accueil avec derniers commits et calendrier GitHub. |
| `app/templates/main/about.html` | Page À propos rendue depuis un fichier Markdown. |
| `app/templates/auth/login.html` | Formulaire de connexion (local + bouton Google OAuth). |
| `app/templates/auth/register.html` | Formulaire d'inscription. |
| `app/templates/admin/dashboard.html` | Tableau de bord admin avec cartes de statistiques. |
| `app/templates/admin/logs.html` | Visionneuse de fichiers de logs applicatifs. |
| `app/templates/sat_tracker/index_sat.html` | Carte Leaflet avec suivi temps réel ISS/Hubble et légende. |
| `app/templates/drive/drive.html` | Interface d'exploration de fichiers avec prévisualisation et téléchargement. |
| `app/templates/whatsapp/whatsapp.html` | Formulaire d'import d'archive WhatsApp. |
| `app/templates/whatsapp/whatsapp_stats.html` | Affichage des statistiques d'analyse de conversation WhatsApp. |
| `app/templates/whatsapp/whatsapp_password.html` | Formulaire de protection par mot de passe des statistiques. |
| `app/templates/resultats_sondage/resultats_sondage.html` | Galerie des graphiques de résultats de sondage. |
| `app/templates/plan_de_classe/index.html` | Interface du générateur de plan de classe (éditeur + génération). |
| `app/templates/film_stream/` | Pages film_stream (catalogue, lecteur, admin) et leur template de base. |
| `app/templates/base/401.html` | Page d'erreur 401 (accès non autorisé). |
| `app/templates/base/404.html` | Page d'erreur 404 (page introuvable). |

### Styles et JavaScript

| Fichier | Description |
|---|---|
| `app/static/style.css` | Feuille de styles globale : variables CSS, mode sombre (`body.dark-mode`), transitions. |
| `app/static/sat_tracker/js/sat_tracker.js` | Suivi satellite côté client : TLE, propagation SGP4, marqueurs Leaflet, terminateur jour/nuit. |
| `app/static/main/about.md` | Contenu Markdown de la page À propos. |
| `app/static/plan_de_classe/` | Styles et script du générateur de plan de classe. |
| `app/static/film_stream/` | Styles film_stream, Video.js et dossier `video/` des films encodés. |

### Tests

| Fichier | Description |
|---|---|
| `tests/conftest.py` | Fixtures pytest : app Flask de test avec SQLite temporaire et répertoire de logs isolé. |
| `tests/blueprints/test_main.py` | Tests pages d'accueil et À propos avec mock subprocess git. |
| `tests/blueprints/test_auth.py` | Tests connexion, déconnexion, inscription, rôles et détection des doublons. |
| `tests/blueprints/test_nasa.py` | Tests endpoint API images NASA et page galerie avec répertoire isolé. |
| `tests/blueprints/test_sat.py` | Tests page tracker satellite et validation de la structure des TLE (ISS/HST). |
| `tests/blueprints/test_drive.py` | Tests explorateur (liste, download, ZIP bulk), sécurité path traversal et prévisualisation. |
| `tests/blueprints/test_oauth.py` | Tests flux Google OAuth avec mock userinfo et accès route protégée après callback. |
| `tests/blueprints/test_plan_de_classe.py` | Tests page, exemple, génération (image JPEG), validation et incompatibilités. |
| `tests/blueprints/test_film_stream.py` | Tests pages, liste des films prêts, token admin, mise à jour et suppression. |

### CI/CD et déploiement

| Fichier | Description |
|---|---|
| `.github/workflows/deploy.yml` | Déploiement manuel SSH sur Raspberry Pi (pull, pip sync, webpack, redémarrage systemd, vérification de chaque appli). |
| `systemd/mon_site.service` | Service systemd unique : Gunicorn gthread (4 workers × 2 threads, port 5000), hardening, `CAP_NET_RAW` pour arp-scan. |
| `systemd/nginx.conf.part` | Configuration Nginx : `lemarc.fr` (+ vidéos film_stream servies en direct), redirection `stream.lemarc.fr`, `api.lemarc.fr` désactivé (410). |
| `bin/build-webpack.sh` | Build des bundles webpack (Fourier, satellites). |
| `bin/change_film.sh` | Encodage ffmpeg d'un film pour le stream + archive dans `~/Film`. |

### Outils de développement

| Fichier | Description |
|---|---|
| `dev_utils/arborescence.py` | Génère un arbre de répertoires ASCII dans un fichier (documentation). |
| `dev_utils/concatener.py` | Concatène les fichiers source par extension en un seul fichier (aide au contexte LLM). |
| `dev_utils/marc.ps1` | Script PowerShell de développement local. |
| `dev_utils/marc2.ps1` | Script PowerShell de développement local (variante). |
| `ruff.toml` | Configuration du linter Ruff (Python 3.11+, longueur de ligne 100, règles E/W/F/I/UP/B). |
| `pytest.ini` | Configuration pytest avec `pythonpath` local. |
| `requirements.txt` | Dépendances Python (Flask, SQLAlchemy, Authlib, pandas, matplotlib, wordcloud…). |
