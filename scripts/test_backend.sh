#!/usr/bin/env bash
# Lance la suite de tests backend.
set -euo pipefail
cd "$(dirname "$0")/../backend"
.venv/bin/python -m pytest tests/ -v "$@"
