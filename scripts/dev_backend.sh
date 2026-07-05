#!/usr/bin/env bash
# Démarre l'API FastAPI en mode développement (rechargement auto).
set -euo pipefail
cd "$(dirname "$0")/../backend"
.venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
