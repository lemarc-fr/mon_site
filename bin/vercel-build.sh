#!/usr/bin/env bash
# Build Vercel (buildCommand de vercel.json), après l'installation des dépendances Python.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

echo "[build] Bundle webpack des épicycles de Fourier"
(cd webpack_src/myFourierEpicycles && npm ci --no-audit --no-fund && npm run webpack-prod)

echo "[build] Version du site et tables de la base"
python bin/vercel_build.py
