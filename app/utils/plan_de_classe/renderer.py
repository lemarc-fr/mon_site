"""
renderer.py — Génération de l'image du plan de classe.

Disposition visuelle :
  - Fond blanc
  - 3 doubles-colonnes séparées par un couloir
  - Chaque place = un rectangle avec "Prénom NOM"
  - Tableau en haut (sens de la classe)
  - Score et violations affichés en bas
"""

from typing import Dict, List, Tuple
from PIL import Image, ImageDraw, ImageFont
import os
from importlib.util import find_spec

from .layout import DOUBLE_COLONNES, get_double_colonne

# ── Dimensions ──────────────────────────────────────────────────────────────
CELL_W = 160        # largeur d'une place
CELL_H = 70         # hauteur d'une place
CELL_PAD = 6        # espace intérieur
COL_GAP = 0        # espace entre les deux colonnes d'une double-colonne
CORRIDOR = 50       # espace entre double-colonnes
MARGIN_X = 60       # marge gauche/droite
MARGIN_TOP = 120    # marge haute (tableau + titre)
MARGIN_BOT = 140    # marge basse (score + violations)

TABLEAU_H = 44
TABLEAU_W_RATIO = 0.75

BG_COLOR = (255, 255, 255)
CELL_FILL = (230, 240, 255)
CELL_BORDER = (80, 110, 180)
TABLEAU_COLOR = (50, 80, 160)
TEXT_COLOR = (20, 20, 60)
TITLE_COLOR = (30, 30, 30)
SCORE_OK_COLOR = (30, 140, 60)
SCORE_BAD_COLOR = (180, 40, 40)
VIOLATION_COLOR = (160, 30, 30)
GREY = (150, 150, 160)


def _premiere_police(noms, taille: int):
    # Sans police système (Vercel), on prend les DejaVu fournies avec matplotlib
    matplotlib = find_spec("matplotlib")
    dossier = os.path.dirname(matplotlib.origin) if matplotlib else ""
    fournies = [os.path.join(dossier, "mpl-data", "fonts", "ttf", nom) for nom in noms]
    for nom in (*noms, *fournies):
        try:
            return ImageFont.truetype(nom, taille)
        except OSError:
            pass
    return ImageFont.load_default(taille)


def _charger_police(taille: int):
    return _premiere_police(
        ("DejaVuSans-Bold.ttf", "DejaVuSans.ttf", "Arial.ttf", "LiberationSans-Bold.ttf"), taille
    )


def _charger_police_fine(taille: int):
    return _premiere_police(("DejaVuSans.ttf", "Arial.ttf", "LiberationSans-Regular.ttf"), taille)


def _x_double_colonne(dc: int) -> int:
    """Retourne le x de la colonne gauche d'une double-colonne."""
    x = MARGIN_X
    for i in range(dc):
        x += 2 * CELL_W + COL_GAP + CORRIDOR
    return x


def _x_colonne(col: int) -> int:
    dc = get_double_colonne(col)
    x = _x_double_colonne(dc)
    # colonnes paires = gauche, impaires = droite
    if col % 2 == 1:
        x += CELL_W + COL_GAP
    return x


def _y_rang(rang: int) -> int:
    return MARGIN_TOP + rang * (CELL_H + CELL_PAD)


def calculer_dimensions() -> Tuple[int, int]:
    max_rangs = max(nb for nb, _, _ in DOUBLE_COLONNES)
    largeur = (
        MARGIN_X * 2
        + len(DOUBLE_COLONNES) * (2 * CELL_W + COL_GAP)
        + (len(DOUBLE_COLONNES) - 1) * CORRIDOR
    )
    hauteur = MARGIN_TOP + max_rangs * (CELL_H + CELL_PAD) + MARGIN_BOT
    return largeur, hauteur


def generer_image(
    placement: Dict[Tuple[int, int], str],
    score: int,
    violations: List[str],
    chemin_sortie: str,
) -> None:
    largeur, hauteur = calculer_dimensions()
    img = Image.new("RGB", (largeur, hauteur), BG_COLOR)
    draw = ImageDraw.Draw(img)

    font_titre = _charger_police(20)
    font_cell = _charger_police(13)
    font_cell_fine = _charger_police_fine(11)
    font_score = _charger_police(16)
    font_viol = _charger_police_fine(11)
    font_tableau = _charger_police(15)
    font_rang = _charger_police_fine(10)

    # ── Titre ────────────────────────────────────────────────────────────────
    titre = "Plan de Classe"
    draw.text((largeur // 2, 18), titre, font=font_titre, fill=TITLE_COLOR, anchor="mt")

    # ── Tableau (haut de la salle) ────────────────────────────────────────────
    tab_w = int(largeur * TABLEAU_W_RATIO)
    tab_x = (largeur - tab_w) // 2
    tab_y = 50
    draw.rectangle([tab_x, tab_y, tab_x + tab_w, tab_y + TABLEAU_H],
                   fill=TABLEAU_COLOR, outline=(30, 50, 120), width=2)
    draw.text((largeur // 2, tab_y + TABLEAU_H // 2), "Tableau",
              font=font_tableau, fill=(255, 255, 255), anchor="mm")

    # ── Étiquettes de rangs ───────────────────────────────────────────────────
    max_rangs = max(nb for nb, _, _ in DOUBLE_COLONNES)
    for r in range(max_rangs):
        y = _y_rang(r) + CELL_H // 2
        draw.text((MARGIN_X - 10, y), f"R{r + 1}", font=font_rang, fill=GREY, anchor="rm")

    # ── Étiquettes de double-colonnes ─────────────────────────────────────────
    for i, (nb_rangs, col_g, col_d) in enumerate(DOUBLE_COLONNES):
        x_g = _x_colonne(col_g)
        x_d = _x_colonne(col_d)
        x_centre = (x_g + x_d + CELL_W) // 2
        y_label = MARGIN_TOP - 22
        draw.text((x_centre, y_label), f"Col. {i + 1}", font=font_rang,
                  fill=(100, 100, 140), anchor="mm")

    # ── Places ────────────────────────────────────────────────────────────────
    for (rang, col), eleve in placement.items():
        x = _x_colonne(col)
        y = _y_rang(rang)
        # Rectangle
        draw.rectangle([x, y, x + CELL_W, y + CELL_H],
                       fill=CELL_FILL, outline=CELL_BORDER, width=2)

        # Texte : "Prénom NOM" sur deux lignes si nécessaire
        parties = eleve.split(" ", 1)
        prenom = parties[0] if parties else ""
        nom = parties[1] if len(parties) > 1 else ""
        cx = x + CELL_W // 2
        if nom:
            draw.text((cx, y + CELL_H // 2 - 8), prenom,
                      font=font_cell_fine, fill=TEXT_COLOR, anchor="mm")
            draw.text((cx, y + CELL_H // 2 + 8), nom,
                      font=font_cell, fill=TEXT_COLOR, anchor="mm")
        else:
            draw.text((cx, y + CELL_H // 2), prenom,
                      font=font_cell, fill=TEXT_COLOR, anchor="mm")

    # ── Places vides ──────────────────────────────────────────────────────────
    from .layout import PLACES
    places_occupees = set(placement.keys())
    for (rang, col) in PLACES:
        if (rang, col) not in places_occupees:
            x = _x_colonne(col)
            y = _y_rang(rang)
            draw.rectangle([x, y, x + CELL_W, y + CELL_H],
                           fill=(245, 245, 245), outline=(200, 200, 200), width=1)
            draw.text((x + CELL_W // 2, y + CELL_H // 2), "—",
                      font=font_cell_fine, fill=(200, 200, 200), anchor="mm")
    """
    # ── Score ─────────────────────────────────────────────────────────────────
    y_score = hauteur - MARGIN_BOT + 14
    couleur_score = SCORE_OK_COLOR if score == 5 else SCORE_BAD_COLOR
    draw.text((MARGIN_X, y_score),
              f"Score : {score}/5", font=font_score, fill=couleur_score)

    nb_viol = len(violations)
    mention = "✓ Aucune violation" if nb_viol == 0 else f"⚠ {nb_viol} violation(s)"
    draw.text((MARGIN_X + 160, y_score), mention, font=font_score,
              fill=SCORE_OK_COLOR if nb_viol == 0 else SCORE_BAD_COLOR)

    # ── Violations ────────────────────────────────────────────────────────────
    y_viol = y_score + 28
    for i, v in enumerate(violations[:6]):
        draw.text((MARGIN_X, y_viol + i * 16), f"• {v}",
                  font=font_viol, fill=VIOLATION_COLOR)
    if len(violations) > 6:
        draw.text((MARGIN_X, y_viol + 6 * 16),
                  f"  … et {len(violations) - 6} autres violations",
                  font=font_viol, fill=VIOLATION_COLOR)
    """
    # ── Sauvegarde ────────────────────────────────────────────────────────────
    os.makedirs(os.path.dirname(chemin_sortie), exist_ok=True)
    img.save(chemin_sortie, "JPEG", quality=95)
    print(f"  Image sauvegardée → {chemin_sortie}")