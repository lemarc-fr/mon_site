"""
edo.py — Familles de solutions d'équations différentielles.

On ne résout pas l'équation : on part de sa solution générale, écrite avec
ses constantes d'intégration A (premier ordre) ou A et B (second ordre),
par exemple y = A*cos(x) + B*sin(x). Chaque valeur des constantes donne
une solution ; on les trace toutes.

Les expressions saisies sont analysées avec `ast` et seuls les nœuds d'une liste
blanche sont acceptés (nombres, variables, opérations, fonctions usuelles) :
aucune évaluation de code Python arbitraire.
"""

import ast

import numpy as np

LONGUEUR_MAX = 200

FONCTIONS = {
    "sin": np.sin,
    "cos": np.cos,
    "tan": np.tan,
    "asin": np.arcsin,
    "acos": np.arccos,
    "atan": np.arctan,
    "arcsin": np.arcsin,
    "arccos": np.arccos,
    "arctan": np.arctan,
    "sinh": np.sinh,
    "cosh": np.cosh,
    "tanh": np.tanh,
    "exp": np.exp,
    "log": np.log,
    "ln": np.log,
    "sqrt": np.sqrt,
    "abs": np.abs,
    "sign": np.sign,
    "floor": np.floor,
}
CONSTANTES = {"pi": np.pi, "e": np.e}

OPERATEURS = {
    ast.Add: np.add,
    ast.Sub: np.subtract,
    ast.Mult: np.multiply,
    ast.Div: np.divide,
    ast.Pow: np.power,
    ast.Mod: np.mod,
}


class ExpressionInvalide(ValueError):
    pass


def _constante(valeur):
    return lambda env: valeur


def _variable(nom):
    return lambda env: env[nom]


def _construire(noeud, variables):
    """Fonction env → valeur pour un nœud de la liste blanche, sinon erreur."""
    if isinstance(noeud, ast.Constant) and isinstance(noeud.value, int | float):
        try:
            return _constante(float(noeud.value))
        except OverflowError:
            raise ExpressionInvalide("nombre trop grand") from None
    if isinstance(noeud, ast.Name):
        if noeud.id in variables:
            return _variable(noeud.id)
        if len(noeud.id) == 1 and noeud.id.upper() in variables:  # a, b → A, B
            return _variable(noeud.id.upper())
        if noeud.id in CONSTANTES:
            return _constante(CONSTANTES[noeud.id])
        raise ExpressionInvalide(f"nom inconnu : {noeud.id}")
    if isinstance(noeud, ast.BinOp) and type(noeud.op) in OPERATEURS:
        op = OPERATEURS[type(noeud.op)]
        gauche, droite = _construire(noeud.left, variables), _construire(noeud.right, variables)
        return lambda env: op(gauche(env), droite(env))
    if isinstance(noeud, ast.UnaryOp) and isinstance(noeud.op, ast.USub | ast.UAdd):
        operande = _construire(noeud.operand, variables)
        signe = -1.0 if isinstance(noeud.op, ast.USub) else 1.0
        return lambda env: signe * operande(env)
    if isinstance(noeud, ast.Call) and isinstance(noeud.func, ast.Name):
        return _appel(noeud, variables)
    raise ExpressionInvalide("expression non reconnue")


def _appel(noeud, variables):
    nom = noeud.func.id
    if nom not in FONCTIONS:
        raise ExpressionInvalide(f"fonction inconnue : {nom}")
    if len(noeud.args) != 1 or noeud.keywords:
        raise ExpressionInvalide(f"{nom} prend un seul argument")
    fonction = FONCTIONS[nom]
    argument = _construire(noeud.args[0], variables)
    return lambda env: fonction(argument(env))


def compiler(expression, variables=("x", "A", "B")):
    """Transforme une expression texte en fonction numpy f(**variables)."""
    texte = (expression or "").strip().replace("^", "**").replace("²", "**2")
    if not texte:
        raise ExpressionInvalide("expression vide")
    if len(texte) > LONGUEUR_MAX:
        raise ExpressionInvalide(f"expression trop longue ({LONGUEUR_MAX} caractères au plus)")
    try:
        arbre = ast.parse(texte, mode="eval").body
    except SyntaxError:
        raise ExpressionInvalide(
            "syntaxe incorrecte (la multiplication s'écrit avec *, ex. 2*x)"
        ) from None

    evaluer = _construire(arbre, variables)

    def f(**env):
        with np.errstate(all="ignore"):
            resultat = evaluer(env)
        forme = np.broadcast(*env.values()).shape
        return np.broadcast_to(np.asarray(resultat, dtype=float), forme)

    return f


def _polyligne(xs, ys, fen):
    """Points [x, y] arrondis ; None coupe le tracé (valeur hors fenêtre,
    non définie, ou saut brutal comme une asymptote de tan ou de 1/x)."""
    (xmin, xmax), (ymin, ymax) = fen
    hauteur = ymax - ymin
    bas, haut = ymin - 2 * hauteur, ymax + 2 * hauteur
    points = []
    precedent = None
    for x, y in zip(xs.tolist(), ys.tolist(), strict=True):
        if not (np.isfinite(y) and bas <= y <= haut):
            precedent = None
            if points and points[-1] is not None:
                points.append(None)
            continue
        if precedent is not None and abs(y - precedent) > hauteur and points[-1] is not None:
            points.append(None)
        points.append([round(x, 4), round(y, 4)])
        precedent = y
    while points and points[-1] is None:
        points.pop()
    return points


def valeurs(intervalle, nombre):
    """`nombre` valeurs régulièrement réparties dans [min, max]."""
    vmin, vmax = intervalle
    if nombre <= 1:
        return [round((vmin + vmax) / 2, 6)]
    return [round(float(v), 6) for v in np.linspace(vmin, vmax, nombre)]


def famille(solution, fen, valeurs_a, valeurs_b=(0.0,), nb_points=360):
    """Courbes y(x) pour toutes les combinaisons de constantes (A, B)."""
    (xmin, xmax), _ = fen
    x = np.linspace(xmin, xmax, nb_points)
    courbes = []
    for a in valeurs_a:
        for b in valeurs_b:
            y = solution(x=x, A=np.full_like(x, a), B=np.full_like(x, b))
            courbes.append({"A": a, "B": b, "points": _polyligne(x, y, fen)})
    return courbes


def conditions_initiales(solution, x0, a, b):
    """y(x0) et y'(x0) (différence centrée) ; None si non défini."""
    h = 1e-5
    x = np.array([x0 - h, x0, x0 + h])
    y = solution(x=x, A=np.full(3, a), B=np.full(3, b))
    y0 = float(y[1]) if np.isfinite(y[1]) else None
    pente = float((y[2] - y[0]) / (2 * h)) if np.all(np.isfinite(y)) else None
    return {"x0": x0, "y0": y0, "pente": pente}
