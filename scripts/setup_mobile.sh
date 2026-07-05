#!/usr/bin/env bash
# Installe les dépendances de l'app mobile Expo.
set -euo pipefail
cd "$(dirname "$0")/../mobile"
npx expo install
echo "✅ Mobile prêt. Lancer : cd mobile && npx expo start"
echo "ℹ️  Sur appareil physique : remplacer localhost par l'IP de ta machine dans mobile/app.json (extra.apiUrl)."
