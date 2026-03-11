"""
solver.py — Génération et optimisation du plan de classe.

Stratégie :
1. Placement aléatoire respectant les contraintes "dures" de colonne.
2. Recherche locale (hill-climbing + redémarrages) pour minimiser les violations.
3. Retourne le meilleur placement trouvé avec son score.
"""

import random
from typing import Dict, List, Optional, Tuple

from layout import PLACES, NB_PLACES, get_double_colonne
from constraints import evaluer_placement, calculer_score


def placement_initial(
    eleves: List[str],
    index_contraintes: Dict[str, dict],
    seed: Optional[int] = None,
) -> Dict[Tuple[int, int], str]:
    """
    Crée un placement aléatoire en respectant d'abord les contraintes de colonne,
    puis place les élèves restants sur les places libres.
    """
    rng = random.Random(seed)
    places_disponibles = list(PLACES)
    rng.shuffle(places_disponibles)
    placement: Dict[Tuple[int, int], str] = {}

    eleves_sans_colonne = []
    eleves_avec_colonne = []

    for e in eleves:
        c = index_contraintes.get(e, {})
        if c.get("colonne") is not None:
            eleves_avec_colonne.append(e)
        else:
            eleves_sans_colonne.append(e)

    rng.shuffle(eleves_avec_colonne)
    rng.shuffle(eleves_sans_colonne)

    # Placer d'abord les élèves avec contrainte de colonne
    for eleve in eleves_avec_colonne:
        dc_voulu = index_contraintes[eleve]["colonne"] - 1
        candidates = [p for p in places_disponibles if get_double_colonne(p[1]) == dc_voulu]
        if not candidates:
            candidates = places_disponibles  # fallback
        place = rng.choice(candidates)
        placement[place] = eleve
        places_disponibles.remove(place)

    # Placer les autres
    for eleve in eleves_sans_colonne:
        if not places_disponibles:
            break
        place = places_disponibles.pop(0)
        placement[place] = eleve

    return placement


def voisin(
    placement: Dict[Tuple[int, int], str],
    rng: random.Random,
) -> Dict[Tuple[int, int], str]:
    """Génère un voisin en échangeant deux élèves aléatoires."""
    places = list(placement.keys())
    p1, p2 = rng.sample(places, 2)
    nouveau = dict(placement)
    nouveau[p1], nouveau[p2] = nouveau[p2], nouveau[p1]
    return nouveau


def optimiser(
    eleves: List[str],
    index_contraintes: Dict[str, dict],
    nb_redemarrages: int = 20,
    nb_iterations: int = 2000,
    seed: Optional[int] = 42,
) -> Tuple[Dict[Tuple[int, int], str], int, List[str]]:
    """
    Hill-climbing avec redémarrages aléatoires.
    Retourne (meilleur_placement, meilleur_score, violations).
    """
    rng = random.Random(seed)
    meilleur_placement = None
    meilleur_score = -1
    meilleures_violations: List[str] = []

    for restart in range(nb_redemarrages):
        s = seed + restart if seed is not None else None
        placement = placement_initial(eleves, index_contraintes, seed=s)
        nb_viol, violations = evaluer_placement(placement, index_contraintes)
        score = calculer_score(nb_viol)

        for _ in range(nb_iterations):
            if score == 5:
                break
            candidat = voisin(placement, rng)
            nb_viol_c, violations_c = evaluer_placement(candidat, index_contraintes)
            score_c = calculer_score(nb_viol_c)
            if score_c >= score:
                placement = candidat
                nb_viol = nb_viol_c
                violations = violations_c
                score = score_c

        if score > meilleur_score:
            meilleur_score = score
            meilleur_placement = dict(placement)
            meilleures_violations = violations

        if meilleur_score == 5:
            break

    return meilleur_placement, meilleur_score, meilleures_violations