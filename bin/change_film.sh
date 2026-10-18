#!/bin/bash
set -e

# ---- CONFIG ----
# Fournis par l'application (FILM_STREAM_VIDEO_DIR / FILM_STREAM_ARCHIVE_DIR)
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VIDEO_DIR="${VIDEO_DIR:-$PROJECT_ROOT/app/static/film_stream/video}"
ARCHIVE_DIR="${ARCHIVE_DIR:-$HOME/Film}"
mkdir -p "$VIDEO_DIR" "$ARCHIVE_DIR"

# ---- CHECK ARGS ----
if [ -z "$1" ] || [ -z "$2" ]; then
    echo "Usage: $0 <film_id> /chemin/vers/fichier.{avi,mp4,mkv}"
    echo "  film_id : identifiant numérique du film (ex: 1, 2, ... 10)"
    exit 1
fi

FILM_ID="$1"
SRC="$2"

# Valider que film_id est un entier
if ! [[ "$FILM_ID" =~ ^[0-9]+$ ]]; then
    echo "Erreur: film_id doit être un entier positif"
    exit 1
fi

if [ ! -f "$SRC" ]; then
    echo "Erreur: fichier introuvable: $SRC"
    exit 1
fi

BASENAME="$(basename "$SRC")"
BASENAME_NOEXT="${BASENAME%.*}"
OUTPUT_MP4="$VIDEO_DIR/film_${FILM_ID}.mp4"
OUTPUT_VTT="$VIDEO_DIR/film_${FILM_ID}.vtt"
ARCHIVE_MP4="$ARCHIVE_DIR/${BASENAME_NOEXT}.mp4"

# ---- COPY SOURCE ----
echo "Copie du fichier source..."
TMP_COPY=$(mktemp /tmp/film_stream_XXXXXX.mp4)
cp "$SRC" "$TMP_COPY"
# ---- DETECTION CODEC ----
echo "Analyse du codec source..."
VIDEO_CODEC=$(ffprobe -v error -select_streams v:0 \
    -show_entries stream=codec_name \
    -of default=nokey=1:noprint_wrappers=1 "$TMP_COPY")
AUDIO_CODEC=$(ffprobe -v error -select_streams a:0 \
    -show_entries stream=codec_name \
    -of default=nokey=1:noprint_wrappers=1 "$TMP_COPY")
HAS_SUB=$(ffprobe -v error -select_streams s:0 \
    -show_entries stream=codec_name \
    -of default=nokey=1:noprint_wrappers=1 "$TMP_COPY")

echo "Codec vidéo  : $VIDEO_CODEC"
echo "Codec audio  : $AUDIO_CODEC"
echo "Sous-titres  : ${HAS_SUB:-aucun (intégré)}"

SRT_FILE="${SRC%.*}.srt"
HAS_EXTERNAL_SRT=0
[ -f "$SRT_FILE" ] && HAS_EXTERNAL_SRT=1

# ================================================================
# ÉTAPE 1 — Fichier de stream : film_N.mp4 + film_N.vtt pour Nginx
# ================================================================
echo ""
echo "==> Génération du fichier de stream..."

if [[ "$VIDEO_CODEC" == "h264" && "$AUDIO_CODEC" == "aac" ]]; then
    echo "    H.264/AAC détecté : copie rapide."
    ffmpeg -y -fflags +genpts -i "$TMP_COPY" \
        -c copy -movflags +faststart "$OUTPUT_MP4"
else
    echo "    Ré-encodage en H.264/AAC..."
    ffmpeg -y -fflags +genpts -i "$TMP_COPY" \
        -c:v libx264 -preset slow -crf 20 \
        -c:a aac -b:a 128k \
        -movflags +faststart \
        "$OUTPUT_MP4"
fi

# VTT externe pour VideoJS
echo "    Génération du VTT..."
if [ "$HAS_EXTERNAL_SRT" -eq 1 ]; then
    echo "    SRT externe trouvé : $SRT_FILE"
    ffmpeg -y -i "$SRT_FILE" "$OUTPUT_VTT"
elif [ -n "$HAS_SUB" ]; then
    echo "    Extraction des sous-titres intégrés -> VTT"
    ffmpeg -y -i "$TMP_COPY" -map 0:s:0 "$OUTPUT_VTT"
else
    echo "    Aucun sous-titre — VTT vierge."
    cat > "$OUTPUT_VTT" <<EOL
WEBVTT
00:00:00.000 --> 00:00:00.001
.
EOL
fi

# ================================================================
# ÉTAPE 2 — Archive : MP4 auto-suffisant (vidéo + audio + subs)
#   Format cible : H.264 / AAC / mov_text
#   -> désarchivage = copie rapide garantie (déjà H.264/AAC)
#   -> sous-titres intégrés en piste mov_text (compatible MP4)
# ================================================================
echo ""
echo "==> Génération de l'archive : $ARCHIVE_MP4"

# Construire les arguments ffmpeg dynamiquement selon la source des subs
FFMPEG_INPUTS=(-i "$TMP_COPY")
SUB_MAP=()
SUB_CODEC=()

if [ "$HAS_EXTERNAL_SRT" -eq 1 ]; then
    echo "    Intégration du SRT externe dans l'archive..."
    FFMPEG_INPUTS+=(-i "$SRT_FILE")
    SUB_MAP=(-map 0:v:0 -map 0:a:0 -map 1:0)
    SUB_CODEC=(-c:s mov_text)
elif [ -n "$HAS_SUB" ]; then
    echo "    Intégration des sous-titres source dans l'archive..."
    SUB_MAP=(-map 0:v:0 -map 0:a:0 -map 0:s:0)
    SUB_CODEC=(-c:s mov_text)
else
    echo "    Pas de sous-titres à intégrer."
    SUB_MAP=(-map 0:v:0 -map 0:a:0)
    SUB_CODEC=()
fi

if [[ "$VIDEO_CODEC" == "h264" && "$AUDIO_CODEC" == "aac" ]]; then
    echo "    Source déjà H.264/AAC : copie des streams A/V, encodage subs seulement."
    ffmpeg -y -fflags +genpts \
        "${FFMPEG_INPUTS[@]}" \
        "${SUB_MAP[@]}" \
        -c:v copy \
        -c:a copy \
        "${SUB_CODEC[@]}" \
        -movflags +faststart \
        "$ARCHIVE_MP4"
else
    echo "    Ré-encodage complet pour l'archive..."
    ffmpeg -y -fflags +genpts \
        "${FFMPEG_INPUTS[@]}" \
        "${SUB_MAP[@]}" \
        -c:v libx264 -preset slow -crf 18 \
        -c:a aac -b:a 192k \
        "${SUB_CODEC[@]}" \
        -movflags +faststart \
        "$ARCHIVE_MP4"
fi

# ---- NETTOYAGE ----
echo ""
echo "Suppression de la copie temporaire..."
rm -f "$TMP_COPY"

echo ""
echo "✓ Film $FILM_ID terminé."
echo "  Stream  : $OUTPUT_MP4 + $OUTPUT_VTT"
echo "  Archive : $ARCHIVE_MP4"
