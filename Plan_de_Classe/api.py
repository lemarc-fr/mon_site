"""
api.py — Serveur FastAPI pour le générateur de plan de classe.

Endpoints :
  POST /api/generate   → génère le plan, retourne image base64 + JSON
  GET  /api/example    → retourne le fichier eleves.json d'exemple
  GET  /               → sert le frontend (index.html)
"""

import base64
import json
import os
import tempfile
from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from constraints import construire_index_contraintes
from solver import detecter_incompatibilites, optimiser
from renderer import generer_image
from layout import NB_PLACES

app = FastAPI(title="Plan de Classe API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Schémas ──────────────────────────────────────────────────────────────────

class VoisinageInput(BaseModel):
    eleve: str
    type: str = "diagonale"  # "voisin_table", "voisin_devant_derriere", "a_cote", "diagonale"


class ContrainteInput(BaseModel):
    eleve: str
    pas_cote: List[str] = []
    pas_ensemble: List[str] = []
    intervalle_rang: Optional[List[int]] = None
    colonne: Optional[int] = None
    doit_etre_a_cote_de: Optional[VoisinageInput] = None


class GenerateRequest(BaseModel):
    eleves: List[str]
    contraintes: List[ContrainteInput] = []
    nb_redemarrages: int = 30
    nb_iterations: int = 3000
    seed: Optional[int] = 42


class PlacementResult(BaseModel):
    score: int
    nb_violations: int
    violations: List[str]
    placement: Dict[str, str]   # "[rang, col]" → "Prénom NOM"
    image_base64: str            # JPEG encodé en base64

class Incompatibilites(BaseModel):
    incompatibilites: List[str]

class IncompatibiliteInput(BaseModel):
    eleves: List[str]
    contraintes: List[ContrainteInput] = []

# ── Routes ───────────────────────────────────────────────────────────────────
@app.get("/api/health")
def get_health():
    """Retourne un message de statut."""
    return {"status": "ok"}

@app.get("/api/example")
def get_example():
    """Retourne le fichier eleves.json d'exemple."""
    chemin = os.path.join(os.path.dirname(__file__),"example.json")
    print(chemin)
    if not os.path.exists(chemin):
        raise HTTPException(404, "Fichier exemple introuvable")
    with open(chemin, encoding="utf-8") as f:
        return JSONResponse(json.load(f))

@app.post("/api/incompatibilites", response_model=Incompatibilites)
def incompatibilites(req: IncompatibiliteInput):
    eleves = req.eleves
    contraintes = [c.model_dump() for c in req.contraintes]
    index = construire_index_contraintes(eleves, contraintes)
    incompatibilites = detecter_incompatibilites(eleves, index)
    return Incompatibilites(incompatibilites=incompatibilites)

@app.post("/api/generate", response_model=PlacementResult)
def generate(req: GenerateRequest):
    """
    Génère un plan de classe à partir de la liste d'élèves et des contraintes.
    Retourne le placement, le score, les violations et l'image en base64.
    """
    eleves = req.eleves
    if not eleves:
        raise HTTPException(400, "La liste d'élèves est vide")

    if len(eleves) > NB_PLACES:
        eleves = eleves[:NB_PLACES]

    contraintes_raw = [c.model_dump() for c in req.contraintes]
    index = construire_index_contraintes(eleves, contraintes_raw)

    placement, score, violations = optimiser(
        eleves,
        index,
        nb_redemarrages=req.nb_redemarrages,
        nb_iterations=req.nb_iterations,
        seed=req.seed,
    )

    # Générer l'image en mémoire
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        generer_image(placement, score, violations, tmp_path)
        with open(tmp_path, "rb") as f:
            image_b64 = base64.b64encode(f.read()).decode("utf-8")
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

    placement_serialized = {
        str(list(pos)): eleve
        for pos, eleve in sorted(placement.items())
    }

    return PlacementResult(
        score=score,
        nb_violations=len(violations),
        violations=violations,
        placement=placement_serialized,
        image_base64=image_b64,
    )


# ── Servir le frontend ────────────────────────────────────────────────────────
_frontend_dir = os.path.dirname(__file__)


@app.get("/")
def root():
    return FileResponse(os.path.join(_frontend_dir, "index.html"))

app.mount("/static", StaticFiles(directory=os.path.join(_frontend_dir, "static")))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="127.0.0.1", port=8000, reload=True)
