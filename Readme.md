Projet : creer un generateur de plan de classe

Language : python 

Entré : un fichier json avec contraintes ( schéma : une liste d'élèves : List<String>, contraintes : pour chaque élève ( personnes qui ne doivent pas être a coté, ensemble, dans un intervalle de rang, dans une colonne) )

Structure 
- Ui : sur un fond blanc, des places schématisée par un carré : trois doubles-colonnes (1: 6 rangs, 2: 5 rangs, 3: 5 rangs) dans le carrée : "Prénom NOM"
- Logique métier : score pour combinaison, solution = 5 score max
- main.py : point d'entrée

Sortie : dans un dossier output/
une image de plan de classe plan_de_classe_{score}.jpg, un fichier plan_de_classe_{score}.json ( schéma : Map<List<int>, String>)


# Générateur de Plan de Classe

## Structure du projet

```
plan_de_classe/
├── main.py              # Point d'entrée
├── layout.py            # Structure physique de la salle
├── constraints.py       # Chargement et évaluation des contraintes
├── solver.py            # Optimisation (hill-climbing)
├── renderer.py          # Génération de l'image JPEG
├── exporter.py          # Export JSON
├── eleves.json          # Fichier d'entrée exemple
├── requirements.txt     # Dépendances Python
└── output/              # Fichiers générés
    ├── plan_de_classe_{score}.jpg
    └── plan_de_classe_{score}.json
```

## Installation

```bash
pip install -r requirements.txt
```

## Utilisation

```bash
python main.py                  # utilise eleves.json par défaut
python main.py mon_fichier.json # fichier personnalisé
```

## Format d'entrée (JSON)

```json
{
  "eleves": ["Alice MARTIN", "Bob DUPONT", ...],
  "contraintes": [
    {
      "eleve": "Alice MARTIN",
      "pas_cote": ["Bob DUPONT"],        // ne pas être voisins immédiats
      "pas_ensemble": ["Clara BERNARD"], // pas dans la même double-colonne
      "intervalle_rang": [1, 3],         // rang min et max (1-indexé)
      "colonne": 2                       // double-colonne imposée (1, 2 ou 3)
    }
  ]
}
```

## Structure de la salle

```
           [  TABLEAU  ]

  Col.1       Col.2       Col.3
┌────┬────┐ ┌────┬────┐ ┌────┬────┐
│    │    │ │    │    │ │    │    │  R1
├────┼────┤ ├────┼────┤ ├────┼────┤
│    │    │ │    │    │ │    │    │  R2
├────┼────┤ ├────┼────┤ ├────┼────┤
│    │    │ │    │    │ │    │    │  R3
├────┼────┤ ├────┼────┤ ├────┼────┤
│    │    │ │    │    │ │    │    │  R4
├────┼────┤ ├────┼────┤ ├────┼────┤
│    │    │ │    │    │ │    │    │  R5
├────┼────┤ └────┴────┘ └────┴────┘
│    │    │                          R6
└────┴────┘
6 rangs       5 rangs       5 rangs
= 12 places   = 10 places   = 10 places
                        TOTAL : 32 places
```

## Scoring

| Score | Signification             |
|-------|---------------------------|
| 5/5   | Aucune violation          |
| 4/5   | 1 violation               |
| 3/5   | 2 violations              |
| 2/5   | 3 violations              |
| 1/5   | 4 violations              |
| 0/5   | 5+ violations             |

## Format de sortie JSON

```json
{
  "score": 5,
  "nb_violations": 0,
  "violations": [],
  "placement": {
    "[0, 0]": "Alice MARTIN",
    "[0, 1]": "Bob DUPONT",
    ...
  }
}
```
La clé `[rang, col]` est en 0-indexé (rang 0 = premier rang, col 0 = première colonne).