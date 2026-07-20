# Référence API

Base : `http://localhost:8000` — Swagger interactif : `/docs`
Auth : `Authorization: Bearer <token>` (JWT obtenu via register/login).

## Auth

| Méthode | Route | Description |
|---|---|---|
| POST | `/auth/register` | Crée un compte + profil athlète vide, retourne un token |
| POST | `/auth/login` | Retourne un token |

```bash
curl -X POST localhost:8000/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"a@b.com","password":"motdepasse"}'
# → {"access_token":"eyJ…","token_type":"bearer"}
```

## Profil

| Méthode | Route | Description |
|---|---|---|
| GET | `/me` | Utilisateur + profil athlète |
| PUT | `/me/profile` | Mise à jour partielle du profil |

```bash
curl -X PUT localhost:8000/me/profile -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"age":32,"weight_kg":68,"main_sport":"trail","level":"advanced",
       "digestive_tolerance":"good","nutrition_preference":"mixed",
       "preferred_brands":["Maurten"]}'
```

Valeurs : `main_sport` running|trail|cycling|gravel|triathlon ·
`level` beginner|intermediate|advanced|elite ·
`digestive_tolerance` low|medium|good|very_good ·
`nutrition_preference` gels|drink|bars|mixed ·
`goal` performance|ultra|marathon|trail|cycling|maintenance

## Produits

| Méthode | Route | Description |
|---|---|---|
| GET | `/products` | Bibliothèque (produits de base + les tiens) |
| POST | `/products` | Ajoute un produit personnel |

```bash
curl -X POST localhost:8000/products -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"name":"Gel maison","brand":"DIY","type":"gel","carbs_g":28,
       "sodium_mg":100,"tags":["fait_maison"]}'
```

## Activités & plan

| Méthode | Route | Description |
|---|---|---|
| POST | `/activities` | Crée une activité planifiée |
| GET | `/activities` | Liste (plus récentes en premier) |
| GET | `/activities/{id}` | Détail |
| POST | `/activities/{id}/generate-plan` | Recommandation + plan produits (regénérable) |
| GET | `/activities/{id}/plan` | Plan courant |
| POST | `/activities/{id}/start` | Passe en `in_progress`, horodate le départ |
| POST | `/activities/{id}/fueling-events/{event_id}/confirm` | Prise validée (body optionnel `{"minute": 47}`) |
| POST | `/activities/{id}/fueling-events/{event_id}/delay` | Reporte (body optionnel `{"minutes": 5}`) |
| POST | `/activities/{id}/fueling-events/{event_id}/skip` | Ignore la prise |
| POST | `/activities/{id}/intake` | Prise manuelle hors plan |
| POST | `/activities/{id}/feedback` | Feedback post-activité (clôture l'activité) |

```bash
curl -X POST localhost:8000/activities -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"sport":"trail","planned_duration_min":180,"planned_distance_km":25,
       "elevation_gain_m":1400,"intensity":"race","temperature_c":18,
       "goal":"race","has_aid_stations":true}'
```

Réponse de `generate-plan` (extrait) :

```json
{
  "carbs_per_hour": 90,
  "total_carbs": 270,
  "hydration_note": "Vise 400-600 ml d'eau par heure…",
  "sodium_note": "300-600 mg de sodium par heure…",
  "warnings": ["Trail avec 1400 m de D+ : anticipe les prises 10-15 min AVANT les grosses montées…"],
  "explanation": "Pour 180 min d'effort à intensité « race »…",
  "events": [
    {
      "id": 1, "minute": 25, "product_name": "Maurten Gel 100",
      "carbs_g": 25, "caffeine_mg": 0,
      "instruction": "Prends un gel Gel 100 avec 100 ml d'eau.",
      "reason": "Commencer tôt, avant l'apparition de la faim…",
      "status": "planned"
    }
  ],
  "summary": {
    "total_carbs": 260, "avg_carbs_per_hour": 86.7, "gel_count": 6,
    "products_to_carry": {"Maurten Gel 100": 4, "Ravito Banane": 2}
  }
}
```

Feedback :

```bash
curl -X POST localhost:8000/activities/1/feedback -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"energy":4,"hunger":2,"gi_distress":"none","nausea":false,"cramps":false,
       "bonk":false,"well_tolerated_products":["Maurten Gel 100"],
       "poorly_tolerated_products":[],"comments":"RAS"}'
```

## Bilan & imports (MVP 2)

| Méthode | Route | Description |
|---|---|---|
| GET | `/activities/{id}/summary` | Bilan : plan prévu vs prises réelles (adhérence %, verdict) |
| GET | `/integrations/strava/connect` | URL d'autorisation OAuth Strava |
| GET | `/integrations/strava/callback` | Callback OAuth (navigateur) |
| POST | `/integrations/strava/import` | Importe les dernières activités Strava (dédupliqué) |
| POST | `/imports/gpx?sport=trail` | Upload d'un fichier GPX → activité terminée |

Prérequis Strava : créer une app sur https://www.strava.com/settings/api
(« Authorization Callback Domain » = `localhost` en dev) et renseigner
`STRAVA_CLIENT_ID` / `STRAVA_CLIENT_SECRET` dans `backend/.env`.

```bash
curl -X POST "localhost:8000/imports/gpx?sport=trail" \
  -H "Authorization: Bearer $TOKEN" -F "file=@sortie.gpx"
```

## Profil digestif & intégrations

| Méthode | Route | Description |
|---|---|---|
| GET | `/digestive-profile` | Score, max toléré, prochaine cible, produits ± |
| GET | `/integrations/status` | Statut des 5 providers (Strava réel, autres mockés) |

## Codes d'erreur

- `401` token manquant/invalide · `404` ressource absente ou pas à toi ·
  `409` conflit (email pris, feedback déjà envoyé, activité déjà démarrée) ·
  `422` validation Pydantic.
