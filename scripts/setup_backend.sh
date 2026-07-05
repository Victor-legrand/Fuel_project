#!/usr/bin/env bash
# Installe l'environnement backend (venv + dépendances + .env).
set -euo pipefail
cd "$(dirname "$0")/../backend"

python3 -m venv .venv
.venv/bin/pip install --upgrade pip -q
.venv/bin/pip install -r requirements-dev.txt

if [ ! -f .env ]; then
  cp .env.example .env
  echo "→ backend/.env créé depuis .env.example (pense à changer SECRET_KEY)."
fi

echo "✅ Backend prêt. Lancer : ./scripts/dev_backend.sh"
