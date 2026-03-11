"""
exporter.py — Export du plan de classe en JSON.

Format de sortie :
  Map<List<int>, String> → { "[rang, col]": "Prénom NOM", … }
"""

import json
import os
from typing import Dict, Tuple


def exporter_json(
    placement: Dict[Tuple[int, int], str],
    score: int,
    violations: list,
    chemin_sortie: str,
) -> None:
    """Sérialise le placement en JSON avec métadonnées."""
    data = {
        "score": score,
        "nb_violations": len(violations),
        "violations": violations,
        "placement": {
            str(list(pos)): eleve
            for pos, eleve in sorted(placement.items())
        },
    }
    os.makedirs(os.path.dirname(chemin_sortie), exist_ok=True)
    with open(chemin_sortie, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"  JSON sauvegardé   → {chemin_sortie}")