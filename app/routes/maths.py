"""
maths.py — Pages de mathématiques (préfixe /maths).

  GET  /                              → sommaire
  GET  /fourier                       → épicycles de Fourier (bundle webpack)
  GET  /geogebra                      → figure GeoGebra intégrée
  GET  /equations_differentielles     → familles de solutions d'une EDO
  POST /api/edo                       → courbes de la famille de solutions (JSON)
"""

import json
import os
import re

from flask import Blueprint, current_app, jsonify, render_template, request

from app.utils import edo

maths_bp = Blueprint("maths", __name__, template_folder="../templates/maths")

PAGES = [
    (
        "maths.equations_differentielles",
        "Équations différentielles",
        "Toutes les solutions d'une équation du premier ou du second ordre, "
        "selon les constantes d'intégration A et B.",
    ),
    (
        "maths.fourier",
        "Épicycles de Fourier",
        "Des cercles qui tournent redessinent n'importe quel contour, avec le calcul pas à pas.",
    ),
    ("maths.geogebra", "Figure GeoGebra", "Une figure interactive GeoGebra."),
]

NB_VALEURS_MAX = 25  # valeurs d'une constante
NB_COURBES_MAX = 100  # courbes au total (A × B)


@maths_bp.route("/")
def index():
    return render_template("maths_index.html", pages=PAGES)


@maths_bp.route("/fourier")
def fourier():
    manifeste = os.path.join(current_app.static_folder, "main", "webpack", "manifest.json")
    with open(manifeste) as f:
        manifest_fourier = json.load(f)
    return render_template("fourier.html", manifest_fourier=manifest_fourier)


@maths_bp.route("/geogebra")
def geogebra():
    return render_template("geogebra.html")


@maths_bp.route("/equations_differentielles")
def equations_differentielles():
    return render_template("equations_differentielles.html")


def _erreur(message, champ=None):
    return jsonify(erreur=message, champ=champ), 400


def _fenetre(donnees):
    try:
        fen = [
            [float(donnees["xmin"]), float(donnees["xmax"])],
            [float(donnees["ymin"]), float(donnees["ymax"])],
        ]
    except (KeyError, TypeError, ValueError):
        return None
    (xmin, xmax), (ymin, ymax) = fen
    valeurs = [xmin, xmax, ymin, ymax]
    if not all(abs(v) < 1e6 for v in valeurs) or xmin >= xmax or ymin >= ymax:
        return None
    return fen


def _plage(donnees, cle, defaut):
    """{"min", "max", "n"} → (min, max, n) borné."""
    plage = donnees.get(cle) or {}
    vmin = float(plage.get("min", defaut[0]))
    vmax = float(plage.get("max", defaut[1]))
    n = int(plage.get("n", defaut[2]))
    if not (abs(vmin) < 1e6 and abs(vmax) < 1e6) or vmin > vmax:
        raise ValueError(cle)
    return vmin, vmax, max(1, min(NB_VALEURS_MAX, n))


def _solution(texte):
    """Accepte « y = … » ou « y(x) = … » devant l'expression."""
    return re.sub(r"^\s*y\s*(\(\s*x\s*\))?\s*=", "", texte or "")


@maths_bp.route("/api/edo", methods=["POST"])
def api_edo():
    donnees = request.get_json(silent=True) or {}
    ordre = 2 if str(donnees.get("ordre")) == "2" else 1

    fen = _fenetre(donnees)
    if fen is None:
        return _erreur("fenêtre invalide : il faut min < max", "fenetre")

    texte = _solution(donnees.get("solution"))
    if ordre == 1 and re.search(r"\b[Bb]\b", texte):
        return _erreur("au premier ordre, une seule constante : A", "solution")
    try:
        solution = edo.compiler(texte, ("x", "A", "B"))
    except edo.ExpressionInvalide as e:
        return _erreur(str(e), "solution")

    try:
        a_min, a_max, n_a = _plage(donnees, "a", (-2, 2, 9))
        b_min, b_max, n_b = _plage(donnees, "b", (-2, 2, 5))
        particuliere = donnees.get("particuliere") or {}
        a_part = float(particuliere.get("A", 1))
        b_part = float(particuliere.get("B", 0)) if ordre == 2 else 0.0
    except (TypeError, ValueError):
        return _erreur("valeurs des constantes invalides : il faut min ≤ max", "constantes")

    varie = donnees.get("varie", "AB") if ordre == 2 else "A"
    valeurs_a = edo.valeurs((a_min, a_max), n_a) if "A" in varie else [a_part]
    valeurs_b = (
        [0.0] if ordre == 1 else (edo.valeurs((b_min, b_max), n_b) if "B" in varie else [b_part])
    )
    # Trop de combinaisons : on éclaircit la plus longue des deux listes
    while len(valeurs_a) * len(valeurs_b) > NB_COURBES_MAX:
        if len(valeurs_b) > len(valeurs_a):
            valeurs_b = valeurs_b[::2]
        else:
            valeurs_a = valeurs_a[::2]

    particuliere = edo.famille(solution, fen, [a_part], [b_part])[0]
    # Conditions initiales en x0 = 0 (ou au milieu de la fenêtre si 0 n'y est pas)
    (xmin, xmax), _ = fen
    x0 = 0.0 if xmin < 0 < xmax else (xmin + xmax) / 2
    particuliere["initiale"] = edo.conditions_initiales(solution, x0, a_part, b_part)
    # Quand seule la solution particulière bouge, inutile de renvoyer la famille
    if donnees.get("famille") is False:
        return jsonify(particuliere=particuliere)
    return jsonify(
        famille=edo.famille(solution, fen, valeurs_a, valeurs_b), particuliere=particuliere
    )
