#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "[webpack] Building myFourierEpicycles..."
cd "$PROJECT_ROOT/webpack_src/myFourierEpicycles"
npm install
npm run webpack

echo "[webpack] Building sat..."
cd "$PROJECT_ROOT/webpack_src/sat"
npm install
npm run build

echo "[webpack] All builds complete."
