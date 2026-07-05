#!/usr/bin/env bash
# Crée la base PostgreSQL locale pour FuelPilot (nécessite un serveur Postgres).
# Alternative sans Postgres : DATABASE_URL=sqlite:///./fuelpilot.db dans backend/.env
set -euo pipefail

DB_USER="${FUELPILOT_DB_USER:-fuelpilot}"
DB_PASS="${FUELPILOT_DB_PASS:-fuelpilot}"
DB_NAME="${FUELPILOT_DB_NAME:-fuelpilot}"

psql postgres <<SQL
DO \$\$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '${DB_USER}') THEN
      CREATE ROLE ${DB_USER} LOGIN PASSWORD '${DB_PASS}';
   END IF;
END
\$\$;
SQL

createdb -O "${DB_USER}" "${DB_NAME}" 2>/dev/null || echo "Base ${DB_NAME} déjà existante."
echo "✅ PostgreSQL prêt : postgresql+psycopg://${DB_USER}:${DB_PASS}@localhost:5432/${DB_NAME}"
