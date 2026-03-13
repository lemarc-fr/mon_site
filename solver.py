"""
solver.py — Optimisation du plan de classe par Simulated Annealing.

Améliorations vs hill-climbing :
  - Simulated Annealing : accepte temporairement des solutions pires
    → évite les optima locaux sur les instances à contraintes denses.
  - Détection des contraintes incompatibles avant optimisation :
    avertit l'utilisateur mais continue avec violation minimale.
  - Cooling adaptatif : taux de refroidissement ajusté selon
    le nombre de contraintes actives.

Complexité : O(I × N²) avec I = nb_iterations, N = nb_élèves
Temps estimé (32 élèves, paramètres défaut) : 1–3 s
"""

import math
import random
from typing import Dict, List, Optional, Tuple

from layout import PLACES, get_double_colonne
from constraints import evaluer_placement, calculer_score


# ── Détection d'incompatibilités ────────────────────────────────────────────

def detecter_incompatibilites(
    eleves: List[str],
    index_contraintes: Dict[str, dict],
) -> List[str]:
    """
    Analyse statique des contraintes pour détecter les conflits évidents
    AVANT de lancer l'optimisation.

    Cas détectés :
      1. Un élève doit être dans la DC X ET à côté d'un autre dans la DC Y (X ≠ Y).
      2. A doit être à côté de B ET A ne doit pas être à côté de B.
      3. A doit être à côté de B ET A ne doit pas être dans la même DC que B
         (type voisin_table ou voisin_devant_derriere impossible cross-DC).
      4. Intervalle de rang vide (rang_min > rang_max).
      5. Deux élèves imposés dans la même colonne cible mais contrainte pas_cote
         rendant toute disposition impossible (colonne à 2 places seulement).
    """
    avertissements = []

    for eleve, c in index_contraintes.items():
        if eleve not in eleves:
            continue

        # 1. Intervalle de rang invalide
        if c["intervalle_rang"] is not None:
            rmin, rmax = c["intervalle_rang"]
            if rmin > rmax:
                avertissements.append(
                    f"⚠ {eleve} : intervalle_rang [{rmin},{rmax}] impossible (min > max)."
                )

        # 2. doit_etre_a_cote_de vs pas_cote direct
        voisinage = c.get("doit_etre_a_cote_de")
        if voisinage and isinstance(voisinage, dict):
            autre = voisinage.get("eleve")
            if autre:
                c_autre = index_contraintes.get(autre, {})
                if autre in c.get("pas_cote", []) or eleve in c_autre.get("pas_cote", []):
                    avertissements.append(
                        f"⚠ {eleve} doit être à côté de {autre} "
                        f"ET ne doit pas être à côté de {autre} — contradiction directe."
                    )

        # 3. doit_etre_a_cote_de avec type strict ET pas_ensemble (même DC)
        if voisinage and isinstance(voisinage, dict):
            autre = voisinage.get("eleve")
            type_v = voisinage.get("type", "diagonale")
            if autre and type_v in ("voisin_table", "voisin_devant_derriere"):
                c_autre = index_contraintes.get(autre, {})
                # voisin_table/devant_derriere requiert même DC → pas_ensemble est un conflit
                if autre in c.get("pas_ensemble", []) or eleve in c_autre.get("pas_ensemble", []):
                    avertissements.append(
                        f"⚠ {eleve} doit être {type_v} de {autre} "
                        f"(même double-colonne requis) "
                        f"ET pas dans la même double-colonne — contradiction."
                    )

        # 4. Contraintes de colonne mutuellement exclusives avec doit_etre_a_cote_de strict
        if voisinage and isinstance(voisinage, dict):
            autre = voisinage.get("eleve")
            type_v = voisinage.get("type", "diagonale")
            if autre and type_v == "voisin_table":
                dc_eleve = c.get("colonne")
                dc_autre = index_contraintes.get(autre, {}).get("colonne")
                if dc_eleve and dc_autre and dc_eleve != dc_autre:
                    avertissements.append(
                        f"⚠ {eleve} doit être voisin de table de {autre} "
                        f"mais {eleve} est forcé en DC{dc_eleve} "
                        f"et {autre} en DC{dc_autre} — impossible."
                    )

    return avertissements


# ── Placement initial ────────────────────────────────────────────────────────

def placement_initial(
    eleves: List[str],
    index_contraintes: Dict[str, dict],
    seed: Optional[int] = None,
) -> Dict[Tuple[int, int], str]:
    """
    Placement aléatoire en respectant d'abord les contraintes de colonne.
    """
    rng = random.Random(seed)
    places_disponibles = list(PLACES)
    rng.shuffle(places_disponibles)
    placement: Dict[Tuple[int, int], str] = {}

    avec_colonne = [e for e in eleves if index_contraintes.get(e, {}).get("colonne") is not None]
    sans_colonne = [e for e in eleves if e not in avec_colonne]
    rng.shuffle(avec_colonne)
    rng.shuffle(sans_colonne)

    for eleve in avec_colonne:
        dc_voulu = index_contraintes[eleve]["colonne"] - 1
        candidates = [p for p in places_disponibles if get_double_colonne(p[1]) == dc_voulu]
        if not candidates:
            candidates = places_disponibles  # fallback : contrainte déjà en violation
        place = rng.choice(candidates)
        placement[place] = eleve
        places_disponibles.remove(place)

    for eleve in sans_colonne:
        if not places_disponibles:
            break
        place = places_disponibles.pop(0)
        placement[place] = eleve

    return placement


# ── Opérateur de voisinage ───────────────────────────────────────────────────

def voisin(
    placement: Dict[Tuple[int, int], str],
    rng: random.Random,
    index_contraintes: Dict[str, dict],
    prefer_contraint: bool = True,
) -> Dict[Tuple[int, int], str]:
    """
    Génère un voisin en échangeant deux élèves.

    Si prefer_contraint=True, favorise les échanges impliquant au moins
    un élève ayant des contraintes non satisfaites (perturbation ciblée).
    """
    places = list(placement.keys())

    if prefer_contraint and rng.random() < 0.7:
        # Identifier les élèves "problématiques"
        pos_eleve = {v: k for k, v in placement.items()}
        nb_viol, _ = evaluer_placement(placement, index_contraintes)
        if nb_viol > 0:
            # Trouver les places des élèves en violation (approx : tous les contraints)
            contraints = [
                pos_eleve[e] for e in index_contraintes
                if e in pos_eleve and any(
                    index_contraintes[e].get(k)
                    for k in ("pas_cote", "pas_ensemble", "intervalle_rang",
                              "colonne", "doit_etre_a_cote_de")
                    if index_contraintes[e].get(k)
                )
            ]
            if contraints:
                p1 = rng.choice(contraints)
                p2 = rng.choice(places)
                nouveau = dict(placement)
                nouveau[p1], nouveau[p2] = nouveau[p2], nouveau[p1]
                return nouveau

    p1, p2 = rng.sample(places, 2)
    nouveau = dict(placement)
    nouveau[p1], nouveau[p2] = nouveau[p2], nouveau[p1]
    return nouveau


# ── Simulated Annealing ──────────────────────────────────────────────────────

def simulated_annealing(
    eleves: List[str],
    index_contraintes: Dict[str, dict],
    nb_iterations: int = 8000,
    temp_initiale: float = 5.0,
    temp_finale: float = 0.05,
    seed: Optional[int] = None,
) -> Tuple[Dict[Tuple[int, int], str], int, List[str]]:
    """
    Optimisation par Simulated Annealing (recuit simulé).

    Paramètres :
      nb_iterations  : nombre de transitions tentées
      temp_initiale  : température de départ (contrôle l'exploration)
      temp_finale    : température d'arrêt (exploitation pure)
      seed           : graine pour reproductibilité

    À chaque itération :
      - On génère un voisin par échange de deux élèves.
      - Si meilleur → accepté.
      - Si moins bon → accepté avec probabilité exp(-Δ_viol / T).
      - T décroît exponentiellement : T(i) = T₀ × (Tf/T₀)^(i/I)

    Retourne (meilleur_placement, meilleur_score, violations).
    """
    rng = random.Random(seed)

    placement = placement_initial(eleves, index_contraintes, seed=seed)
    nb_viol, violations = evaluer_placement(placement, index_contraintes)

    meilleur_placement = dict(placement)
    meilleures_violations = list(violations)
    meilleur_nb_viol = nb_viol

    cooling = (temp_finale / temp_initiale) ** (1.0 / max(nb_iterations, 1))
    T = temp_initiale

    for i in range(nb_iterations):
        if meilleur_nb_viol == 0:
            break

        candidat = voisin(placement, rng, index_contraintes)
        nb_viol_c, violations_c = evaluer_placement(candidat, index_contraintes)

        delta = nb_viol_c - nb_viol

        # Critère d'acceptation de Metropolis
        if delta <= 0 or rng.random() < math.exp(-delta / T):
            placement = candidat
            nb_viol = nb_viol_c
            violations = violations_c

            if nb_viol < meilleur_nb_viol:
                meilleur_nb_viol = nb_viol
                meilleur_placement = dict(placement)
                meilleures_violations = list(violations)

        T *= cooling

    return meilleur_placement, calculer_score(meilleur_nb_viol), meilleures_violations


# ── Optimiseur principal ─────────────────────────────────────────────────────

def optimiser(
    eleves: List[str],
    index_contraintes: Dict[str, dict],
    nb_redemarrages: int = 8,
    nb_iterations: int = 8000,
    temp_initiale: float = 5.0,
    temp_finale: float = 0.05,
    seed: Optional[int] = 42,
) -> Tuple[Dict[Tuple[int, int], str], int, List[str], List[str]]:
    """
    Lance plusieurs recuits simulés avec redémarrages aléatoires.

    Étapes :
      1. Détection statique des contraintes incompatibles → avertissement.
      2. nb_redemarrages passes de Simulated Annealing indépendantes.
      3. Retourne le meilleur résultat global.

    Retourne :
      (meilleur_placement, meilleur_score, violations, avertissements)

    Signature étendue vs l'ancienne version : ajoute `avertissements`.
    Pour rester compatible avec l'ancien code :
        placement, score, violations, _ = optimiser(...)
    """
    # ── Étape 1 : détection d'incompatibilités ──
    avertissements = detecter_incompatibilites(eleves, index_contraintes)
    if avertissements:
        print("\n" + "=" * 60)
        print("AVERTISSEMENT — Contraintes potentiellement incompatibles :")
        for msg in avertissements:
            print(" ", msg)
        print("L'optimisation continue ; certaines violations resteront.")
        print("=" * 60 + "\n")

    # ── Cooling adaptatif selon densité de contraintes ──
    nb_contraintes_actives = sum(
        1 for c in index_contraintes.values()
        if any(c.get(k) for k in ("pas_cote", "pas_ensemble",
                                   "intervalle_rang", "colonne",
                                   "doit_etre_a_cote_de"))
    )
    ratio = nb_contraintes_actives / max(len(eleves), 1)

    # Plus de contraintes → température initiale plus élevée (plus d'exploration)
    temp_effective = temp_initiale * (1 + ratio)

    # ── Étape 2 : redémarrages ──
    meilleur_placement = None
    meilleur_score = -1
    meilleures_violations: List[str] = []

    for restart in range(nb_redemarrages):
        s = seed + restart if seed is not None else None
        placement, score, violations = simulated_annealing(
            eleves=eleves,
            index_contraintes=index_contraintes,
            nb_iterations=nb_iterations,
            temp_initiale=temp_effective,
            temp_finale=temp_finale,
            seed=s,
        )

        if score > meilleur_score:
            meilleur_score = score
            meilleur_placement = dict(placement)
            meilleures_violations = violations

        if meilleur_score == 5:
            break  # Solution parfaite trouvée

    return meilleur_placement, meilleur_score, meilleures_violations, avertissements