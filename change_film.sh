#!/bin/bash
set -e

# ---- CONFIG ----
STREAM_DIR="$HOME/Web/film_stream"
VIDEO_DIR="$STREAM_DIR/video"
ARCHIVE_DIR="$HOME/Film"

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
TMP_COPY="$STREAM_DIR/$BASENAME"
OUTPUT_MP4="$VIDEO_DIR/film_${FILM_ID}.mp4"
OUTPUT_VTT="$VIDEO_DIR/film_${FILM_ID}.vtt"

# ---- COPY SOURCE ----
echo "Copie du fichier source..."
cp "$SRC" "$TMP_COPY"

# ---- DETECTION CODEC ----
echo "Analyse du codec source..."
VIDEO_CODEC=$(ffprobe -v error -select_streams v:0 \
    -show_entries stream=codec_name \
    -of default=nokey=1:noprint_wrappers=1 "$TMP_COPY")
AUDIO_CODEC=$(ffprobe -v error -select_streams a:0 \
    -show_entries stream=codec_name \
    -of default=nokey=1:noprint_wrappers=1 "$TMP_COPY")

echo "Codec vidéo détecté : $VIDEO_CODEC"
echo "Codec audio détecté : $AUDIO_CODEC"

# ---- VIDEO + AUDIO ----
echo "Traitement vidéo + audio -> $OUTPUT_MP4"
if [[ "$VIDEO_CODEC" == "h264" && "$AUDIO_CODEC" == "aac" ]]; then
    echo "Source compatible H.264/AAC, copie rapide avec correction timestamps..."
    ffmpeg -y -fflags +genpts -i "$TMP_COPY" \
        -c copy -movflags +faststart "$OUTPUT_MP4"
else
    echo "Ré-encodage en H.264/AAC..."
    ffmpeg -y -fflags +genpts -i "$TMP_COPY" \
        -c:v libx264 -preset slow -crf 20 \
        -c:a aac -b:a 128k \
        -movflags +faststart \
        "$OUTPUT_MP4"
fi

# ---- SUBTITLES ----
echo "Gestion des sous-titres..."
SRT_FILE="${SRC%.*}.srt"

if [ -f "$SRT_FILE" ]; then
    echo "Fichier SRT externe détecté : $SRT_FILE"
    ffmpeg -y -i "$SRT_FILE" "$OUTPUT_VTT"
elif ffmpeg -i "$TMP_COPY" 2>&1 | grep -q "Subtitle"; then
    echo "Extraction des sous-titres intégrés..."
    ffmpeg -y -i "$TMP_COPY" -map 0:s:0 "$OUTPUT_VTT"
else
    echo "Aucun sous-titre détecté, génération d'un fichier VTT vierge..."
    cat > "$OUTPUT_VTT" <<EOL
WEBVTT
00:00:00.000 --> 00:00:00.001
.
EOL
fi

# ---- ARCHIVE ----
echo "Archivage du fichier original..."
mv "$TMP_COPY" "$ARCHIVE_DIR/"
echo "Film $FILM_ID traité avec succès : $OUTPUT_MP4"