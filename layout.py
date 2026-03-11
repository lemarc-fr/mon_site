"""
layout.py — Définition de la structure physique de la salle de classe.

Structure : 3 doubles-colonnes
  - Double-colonne 1 : 6 rangs  → 12 places (positions col 0-1, rangs 0-5)
  - Double-colonne 2 : 5 rangs  → 10 places (positions col 2-3, rangs 0-4)
  - Double-colonne 3 : 5 rangs  → 10 places (positions col 4-5, rangs 0-4)
Total : 32 places
"""

from dataclasses import dataclass
from typing import List, Tuple

# Chaque double-colonne : (nb_rangs, col_gauche, col_droite)
DOUBLE_COLONNES = [
    (6, 0, 1),
    (5, 2, 3),
    (5, 4, 5),
]

# Nombre total de colonnes
NB_COLONNES = 6


def generer_places() -> List[Tuple[int, int]]:
    """Retourne la liste de toutes les places valides (rang, col)."""
    places = []
    for nb_rangs, col_g, col_d in DOUBLE_COLONNES:
        for rang in range(nb_rangs):
            places.append((rang, col_g))
            places.append((rang, col_d))
    return places


def get_double_colonne(col: int) -> int:
    """Retourne l'indice de la double-colonne (0, 1 ou 2) pour une colonne donnée."""
    if col in (0, 1):
        return 0
    elif col in (2, 3):
        return 1
    else:
        return 2


def sont_cote_a_cote(pos1: Tuple[int, int], pos2: Tuple[int, int]) -> bool:
    """
    Deux élèves sont 'côte à côte' s'ils sont :
    - dans la même double-colonne, même rang (voisins immédiats)
    - dans la même double-colonne, rangs adjacents
    - dans la double-colonne voisine, même rang (bord de couloir)
    """
    rang1, col1 = pos1
    rang2, col2 = pos2
    dc1 = get_double_colonne(col1)
    dc2 = get_double_colonne(col2)

    # Même double-colonne
    if dc1 == dc2:
        if rang1 == rang2:
            return True  # même rang, colonnes g/d
        if abs(rang1 - rang2) == 1 and col1 == col2:
            return True  # rangs adjacents, même colonne

    # Double-colonnes voisines, même rang, colonnes de bord (1 et 2, ou 3 et 4)
    if abs(dc1 - dc2) == 1 and rang1 == rang2:
        bords = {(1, 2), (2, 1), (3, 4), (4, 3)}
        if (col1, col2) in bords:
            return True

    return False


def sont_meme_double_colonne(pos1: Tuple[int, int], pos2: Tuple[int, int]) -> bool:
    """Retourne True si les deux positions sont dans la même double-colonne."""
    return get_double_colonne(pos1[1]) == get_double_colonne(pos2[1])


PLACES = generer_places()
NB_PLACES = len(PLACES)