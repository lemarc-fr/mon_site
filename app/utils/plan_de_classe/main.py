"""
main.py — Point d'entrée du générateur de plan de classe.

Usage (depuis la racine de mon_site) :
    python -m app.utils.plan_de_classe.main [chemin_json]

    chemin_json : chemin vers le fichier d'entrée (défaut : example.json fourni)

Sortie :
    output/plan_de_classe_{score}.jpg
    output/plan_de_classe_{score}.json
"""

import sys
import os

from . import EXEMPLE_JSON
from .constraints import charger_contraintes, construire_index_contraintes
from .solver import detecter_incompatibilites, optimiser
from .renderer import generer_image
from .exporter import exporter_json
from .layout import NB_PLACES


def main(chemin_entree: str = "eleves.json") -> None:
    print("=" * 55)
    print("   Générateur de Plan de Classe")
    print("=" * 55)

    # ── Chargement ────────────────────────────────────────────
    print(f"\n► Chargement de : {chemin_entree}")
    eleves, contraintes_raw = charger_contraintes(chemin_entree)
    print(f"  {len(eleves)} élève(s) chargé(s)")
    print(f"  {len(contraintes_raw)} contrainte(s) définies")

    if len(eleves) > NB_PLACES:
        print(f"\n⚠  AVERTISSEMENT : {len(eleves)} élèves pour {NB_PLACES} places.")
        print(f"   Seuls les {NB_PLACES} premiers seront placés.")
        eleves = eleves[:NB_PLACES]

    index = construire_index_contraintes(eleves, contraintes_raw)
    
    #-- Incompatibilités
    incombatibilite = detecter_incompatibilites(eleves, index)
    if incombatibilite:
        print(f"\n⚠  AVERTISSEMENT : {len(incombatibilite)} incompatibilité(s) détectée(s) :")
        for i in incombatibilite:
            print(f"  • {i}")
    else:
        print("\n✓ Aucune incompatibilité détectée !")

    # ── Optimisation ──────────────────────────────────────────
    print("\n► Optimisation du placement...")
    placement, score, violations = optimiser(
        eleves,
        index,
        nb_redemarrages=30,
        nb_iterations=3000,
        seed=42,
    )

    print(f"\n► Résultat : Score {score}/5")
    if violations:
        print(f"  {len(violations)} violation(s) restante(s) :")
        for v in violations:
            print(f"    • {v}")
    else:
        print("  ✓ Toutes les contraintes sont respectées !")

    # ── Export ────────────────────────────────────────────────
    dossier_sortie = "output"
    base = f"plan_de_classe_{score}"

    chemin_img = os.path.join(dossier_sortie, f"{base}.jpg")
    chemin_json = os.path.join(dossier_sortie, f"{base}.json")

    print(f"\n► Génération des fichiers de sortie...")
    generer_image(placement, score, violations, chemin_img)
    exporter_json(placement, score, violations, chemin_json)

    print(f"\n✓ Terminé ! Fichiers disponibles dans ./{dossier_sortie}/")
    print("=" * 55)


if __name__ == "__main__":
    entree = sys.argv[1] if len(sys.argv) > 1 else EXEMPLE_JSON
    main(entree)