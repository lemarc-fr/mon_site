"""
plan_de_classe.py — Blueprint du générateur de plan de classe.

Endpoints (préfixe /plan_de_classe) :
  GET  /                      → sert le frontend
  GET  /api/health            → statut de l'API
  GET  /api/example           → retourne le fichier example.json
  POST /api/incompatibilites  → détecte les contraintes incompatibles
  POST /api/generate          → génère le plan, retourne image base64 + JSON
"""

import base64
import json
import os
import tempfile

from flask import Blueprint, jsonify, render_template, request
from pydantic import BaseModel, ValidationError

from app.utils.plan_de_classe import EXEMPLE_JSON
from app.utils.plan_de_classe.constraints import construire_index_contraintes
from app.utils.plan_de_classe.layout import NB_PLACES
from app.utils.plan_de_classe.renderer import generer_image
from app.utils.plan_de_classe.solver import detecter_incompatibilites, optimiser

plan_de_classe_bp = Blueprint("plan_de_classe", __name__)


# ── Schémas ──────────────────────────────────────────────────────────────────


class VoisinageInput(BaseModel):
    eleve: str
    type: str = "diagonale"  # "voisin_table", "voisin_devant_derriere", "a_cote", "diagonale"


class ContrainteInput(BaseModel):
    eleve: str
    pas_cote: list[str] = []
    pas_ensemble: list[str] = []
    intervalle_rang: list[int] | None = None
    colonne: int | None = None
    doit_etre_a_cote_de: VoisinageInput | None = None


class GenerateRequest(BaseModel):
    eleves: list[str]
    contraintes: list[ContrainteInput] = []
    nb_redemarrages: int = 30
    nb_iterations: int = 3000
    seed: int | None = 42


class PlacementResult(BaseModel):
    score: int
    nb_violations: int
    violations: list[str]
    placement: dict[str, str]  # "[rang, col]" → "Prénom NOM"
    image_base64: str  # JPEG encodé en base64


class Incompatibilites(BaseModel):
    incompatibilites: list[str]


class IncompatibiliteInput(BaseModel):
    eleves: list[str]
    contraintes: list[ContrainteInput] = []


# ── Erreurs ──────────────────────────────────────────────────────────────────
# Le frontend lit le champ "detail" des réponses en erreur.


def _erreur(status: int, detail):
    return jsonify(detail=detail), status


@plan_de_classe_bp.errorhandler(ValidationError)
def corps_invalide(e: ValidationError):
    return _erreur(422, json.loads(e.json(include_url=False)))


# ── Routes ───────────────────────────────────────────────────────────────────


@plan_de_classe_bp.route("/")
def index():
    return render_template("plan_de_classe/index.html")


@plan_de_classe_bp.route("/api/health")
def get_health():
    """Retourne un message de statut."""
    return {"status": "ok"}


@plan_de_classe_bp.route("/api/example")
def get_example():
    """Retourne le fichier example.json d'exemple."""
    if not os.path.exists(EXEMPLE_JSON):
        return _erreur(404, "Fichier exemple introuvable")
    with open(EXEMPLE_JSON, encoding="utf-8") as f:
        return jsonify(json.load(f))


@plan_de_classe_bp.route("/api/incompatibilites", methods=["POST"])
def incompatibilites():
    req = IncompatibiliteInput.model_validate(request.get_json(silent=True))
    eleves = req.eleves
    contraintes = [c.model_dump() for c in req.contraintes]
    index = construire_index_contraintes(eleves, contraintes)
    return Incompatibilites(incompatibilites=detecter_incompatibilites(eleves, index)).model_dump()


@plan_de_classe_bp.route("/api/generate", methods=["POST"])
def generate():
    """
    Génère un plan de classe à partir de la liste d'élèves et des contraintes.
    Retourne le placement, le score, les violations et l'image en base64.
    """
    req = GenerateRequest.model_validate(request.get_json(silent=True))
    eleves = req.eleves
    if not eleves:
        return _erreur(400, "La liste d'élèves est vide")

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

    # Générer l'image dans un fichier temporaire, puis l'encoder
    with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        generer_image(placement, score, violations, tmp_path)
        with open(tmp_path, "rb") as f:
            image_b64 = base64.b64encode(f.read()).decode("utf-8")
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

    placement_serialized = {str(list(pos)): eleve for pos, eleve in sorted(placement.items())}

    return PlacementResult(
        score=score,
        nb_violations=len(violations),
        violations=violations,
        placement=placement_serialized,
        image_base64=image_b64,
    ).model_dump()
