# Plan de Classe — Web App (FastAPI + Frontend)

## Structure

```
plan_de_classe_web/
├── backend/
│   ├── api.py             ← Serveur FastAPI (point d'entrée)
│   ├── layout.py
│   ├── constraints.py
│   ├── solver.py
│   ├── renderer.py
│   ├── exporter.py
│   ├── eleves.json        ← Exemple fourni via GET /api/example
│   └── requirements.txt
└── frontend/
    └── index.html         ← Single-page app (servi par FastAPI)
```

## Installation

```bash
cd backend
pip install -r requirements.txt
```

## Lancement

```bash
cd backend
python api.py
# → http://localhost:8000
```

Le frontend est servi automatiquement sur `/`.

## API

| Méthode | Route            | Description                              |
|---------|------------------|------------------------------------------|
| GET     | `/api/example`   | Retourne le JSON d'exemple               |
| POST    | `/api/generate`  | Génère un plan, retourne image + JSON    |

### POST /api/generate — corps attendu

```json
{
  "eleves": ["Alice MARTIN", ...],
  "contraintes": [
    {
      "eleve": "Alice MARTIN",
      "pas_cote": ["Bob DUPONT"],
      "pas_ensemble": [],
      "intervalle_rang": [1, 3],
      "colonne": null
    }
  ],
  "nb_redemarrages": 30,
  "nb_iterations": 3000,
  "seed": 42
}
```

### Réponse

```json
{
  "score": 5,
  "nb_violations": 0,
  "violations": [],
  "placement": { "[0, 0]": "Alice MARTIN", ... },
  "image_base64": "/9j/4AAQ..."
}
```

## Usage

1. Ouvrir `http://localhost:8000`
2. Glisser-déposer un fichier `eleves.json` (ou cliquer **Charger l'exemple**)
3. Ajuster les paramètres si besoin
4. Cliquer **⚡ Générer**
5. Télécharger le JPG et/ou le JSON via les boutons **↓ JPG** / **↓ JSON**