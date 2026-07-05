# ⚡ FuelPilot

**Copilote nutritionnel intelligent pour les sports d'endurance** — course à pied, trail, cyclisme, gravel, triathlon.

FuelPilot ne se contente pas de calculer des glucides par heure : il aide l'athlète à **planifier**, **exécuter** (rappels pendant l'effort) et **améliorer** (profil digestif appris sortie après sortie) sa stratégie d'alimentation.

## Structure du monorepo

```
├── backend/    API FastAPI + moteur nutritionnel rule-based (Python 3.11+)
├── mobile/     App React Native Expo + TypeScript (expo-router)
├── docs/       Architecture, logique nutrition, API, intégrations, roadmap
└── scripts/    Installation et développement local
```

## Démarrage rapide

### 1. Backend

```bash
./scripts/setup_backend.sh        # venv + dépendances + .env

# Option A — PostgreSQL (recommandé) :
./scripts/create_db.sh            # crée la base fuelpilot locale

# Option B — SQLite (zéro installation) :
# dans backend/.env : DATABASE_URL=sqlite:///./fuelpilot.db

./scripts/dev_backend.sh          # API sur http://localhost:8000
```

Swagger interactif : http://localhost:8000/docs
La bibliothèque de produits (Maurten, SIS, Neversecond, Precision Fuel…) est insérée automatiquement au premier démarrage.

### 2. Tests

```bash
./scripts/test_backend.sh         # 31 tests (moteur nutrition, plan, API)
```

### 3. Mobile

```bash
./scripts/setup_mobile.sh
cd mobile && npx expo start       # puis i (iOS) ou a (Android)
```

> Sur un appareil physique, remplace `localhost` par l'IP locale de ta machine
> dans `mobile/app.json` → `extra.apiUrl`.

## Exemple d'appel API

```bash
# Inscription
TOKEN=$(curl -s -X POST localhost:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"athlete@exemple.com","password":"motdepasse"}' | jq -r .access_token)

# Profil athlète
curl -s -X PUT localhost:8000/me/profile -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"weight_kg":68,"level":"advanced","digestive_tolerance":"good","nutrition_preference":"mixed"}'

# Créer un trail de 3 h avec 1400 m de D+
ACTIVITY=$(curl -s -X POST localhost:8000/activities -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"sport":"trail","planned_duration_min":180,"elevation_gain_m":1400,"intensity":"race","temperature_c":18,"has_aid_stations":true}')

# Générer le plan nutritionnel
curl -s -X POST "localhost:8000/activities/$(echo $ACTIVITY | jq .id)/generate-plan" \
  -H "Authorization: Bearer $TOKEN" | jq .
```

## Documentation

| Document | Contenu |
|---|---|
| [docs/architecture.md](docs/architecture.md) | Vue d'ensemble technique, choix de conception |
| [docs/nutrition_logic.md](docs/nutrition_logic.md) | Règles du moteur nutritionnel et du profil digestif |
| [docs/api.md](docs/api.md) | Référence des endpoints avec exemples |
| [docs/future_integrations.md](docs/future_integrations.md) | Stratégie Garmin / Suunto / Coros / Strava / Apple Health |
| [docs/product_roadmap.md](docs/product_roadmap.md) | Roadmap MVP 1 → 4 |

## Stack

- **Mobile** : React Native (Expo SDK 52), TypeScript, expo-router, zustand, expo-notifications
- **Backend** : FastAPI, SQLModel, PostgreSQL (SQLite possible en dev), JWT (PyJWT + bcrypt)
- **Tests** : pytest (moteur nutritionnel, générateur de plan, flux API complet)
