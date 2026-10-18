"""
constraints.py — Chargement et évaluation des contraintes.
"""

import json
from typing import Dict, List, Tuple

from .layout import sont_cote_a_cote, sont_meme_double_colonne, get_double_colonne, satisfait_voisinage

def charger_contraintes(chemin: str) -> Tuple[List[str], List[dict]]:
    """Charge le fichier JSON et retourne (élèves, contraintes)."""
    with open(chemin, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["eleves"], data.get("contraintes", [])


def construire_index_contraintes(eleves: List[str], contraintes: List[dict]) -> Dict[str, dict]:
    """Construit un dictionnaire {eleve: contrainte} pour accès rapide."""
    index = {
        e: {"pas_cote": [], "pas_ensemble": [], "intervalle_rang": None, "colonne": None, "doit_etre_a_cote_de": None}
        for e in eleves}
    for c in contraintes:
        nom = c["eleve"]
        if nom in index:
            index[nom] = {
                "pas_cote": c.get("pas_cote", []),
                "pas_ensemble": c.get("pas_ensemble", []),
                "intervalle_rang": c.get("intervalle_rang", None),
                "colonne": c.get("colonne", None),
                "doit_etre_a_cote_de": c.get("doit_etre_a_cote_de", None),
            }
    return index


def evaluer_placement(
    placement: Dict[Tuple[int, int], str],
    index_contraintes: Dict[str, dict],
) -> Tuple[int, List[str]]:
    """
    Évalue un placement et retourne (nb_violations, liste_descriptions).
    Score = 5 - min(nb_violations, 5)  (géré dans solver.py)
    """
    # Inverser : eleve -> position
    pos_eleve: Dict[str, Tuple[int, int]] = {v: k for k, v in placement.items()}
    violations = []

    for eleve, contrainte in index_contraintes.items():
        if eleve not in pos_eleve:
            continue
        pos = pos_eleve[eleve]
        rang, col = pos
        dc = get_double_colonne(col)

        # 1. pas_cote
        for autre in contrainte["pas_cote"]:
            if autre in pos_eleve:
                pos_autre = pos_eleve[autre]
                if sont_cote_a_cote(pos, pos_autre):
                    violations.append(f"{eleve} ne doit pas être à côté de {autre}")

        # 2. pas_ensemble (pas dans la même double-colonne)
        for autre in contrainte["pas_ensemble"]:
            if autre in pos_eleve:
                pos_autre = pos_eleve[autre]
                if sont_meme_double_colonne(pos, pos_autre):
                    violations.append(f"{eleve} ne doit pas être dans la même colonne que {autre}")

        # 3. intervalle_rang
        if contrainte["intervalle_rang"] is not None:
            rang_min, rang_max = contrainte["intervalle_rang"]
            # rangs sont 0-indexés, l'utilisateur donne 1-indexé
            if not (rang_min - 1 <= rang <= rang_max - 1):
                violations.append(
                    f"{eleve} doit être entre les rangs {rang_min} et {rang_max} "
                    f"(actuellement rang {rang + 1})"
                )

        # 4. colonne (double-colonne 1-indexée)
        if contrainte["colonne"] is not None:
            dc_voulu = contrainte["colonne"] - 1  # 0-indexé
            if dc != dc_voulu:
                violations.append(
                    f"{eleve} doit être dans la double-colonne {contrainte['colonne']} "
                    f"(actuellement {dc + 1})"
                )

        # 5. doit_etre_a_cote_de
        voisinage = contrainte.get("doit_etre_a_cote_de")
        if voisinage is not None:
            autre = voisinage.get("eleve") if isinstance(voisinage, dict) else None
            type_v = voisinage.get("type", "diagonale") if isinstance(voisinage, dict) else "diagonale"
            if autre and autre in pos_eleve:
                pos_autre = pos_eleve[autre]
                if not satisfait_voisinage(pos, pos_autre, type_v):
                    type_labels = {
                        "voisin_table": "voisin de table",
                        "voisin_devant_derriere": "voisin devant/derrière",
                        "a_cote": "à côté (couloir)",
                        "diagonale": "en diagonal",
                    }
                    label = type_labels.get(type_v, type_v)
                    violations.append(f"{eleve} doit être {label} de {autre}")

    # Dédupliquer
    violations = list(dict.fromkeys(violations))
    return len(violations), violations


def calculer_score(nb_violations: int) -> int:
    """Score de 0 à 5 : 5 = aucune violation."""
    return max(0, 5 - nb_violations)