# Intégrations montres & plateformes

## Principe d'architecture

Tout passe par `backend/app/integrations/base.py::IntegrationProviderBase` :

```python
get_authorization_url(user_id)          # connexion OAuth/partenaire
import_activities(user_id, since)      # durée, distance, D+, FC, puissance, allure
sync_completed_activity(user_id, id)   # données réelles post-activité
export_fueling_plan(user_id, payload)  # plan vers la montre/plateforme
supports_watch_notifications()         # rappels sur la montre ?
```

Le MVP ne contient que des **mocks** (`mock_providers.py`). Le reste du code ne
dépend jamais d'un SDK concret : remplacer un mock par une vraie implémentation
ne touche ni les routes ni le mobile.

**Règle absolue : aucun scraping non officiel.** Uniquement des API
documentées avec accord explicite des plateformes.

## Plan par plateforme

### Strava — ✅ implémenté (MVP 2)
- OAuth2 + import des dernières activités : `app/integrations/strava.py`
  (mapping sport_type → sports FuelPilot, refresh token, déduplication
  par `external_id`).
- Configuration : app à créer sur strava.com/settings/api, identifiants
  dans `backend/.env`.
- Restant : webhooks (import automatique), cache pour les rate limits,
  chiffrement des tokens avant prod.

### Garmin — MVP 3 (accès partenaire requis)
- **Garmin Connect Developer Program** : approbation nécessaire, à demander tôt.
- *Activity API* : import/synchronisation des activités (webhooks push).
- *Health API* : données santé (sommeil, stress, HRV) pour la personnalisation.
- *Connect IQ* : app/champ de données sur la montre → **rappels de prise au
  poignet et plan visible pendant la course** ; canal `Comm` avec le mobile.

### Suunto — MVP 3 (accès partenaire requis)
- **Suunto Partner API** : import d'activités, webhooks (approbation requise).
- **SuuntoPlus Guides** : format officiel pour pousser un guide chronologique
  sur la montre — idéal pour un plan nutritionnel (« à 35 min : gel 25 g »).
  C'est la voie d'export la plus prometteuse du marché.

### COROS — architecture prête, accès non garanti
- API partenaire existante mais accès restrictif ; ne pas promettre
  l'intégration tant que l'accès n'est pas contractualisé.
- Le provider mock maintient la compatibilité d'interface en attendant.

### Apple Health — côté mobile uniquement
- HealthKit est une API **locale à l'appareil** (pas d'API serveur).
- Implémentation future dans `/mobile` (module natif ou `react-native-health`)
  → poids à jour, activités passées, FC. Nécessite un *development build*
  Expo (pas Expo Go).

## Étapes d'implémentation d'un provider réel

1. Table `IntegrationAccount` : stocker tokens OAuth chiffrés + refresh.
2. Routes `POST /integrations/{provider}/connect` et callback OAuth.
3. Webhooks entrants (Garmin/Suunto poussent les activités terminées).
4. Mapping activité externe → `Activity` (+ champ `external_id`, dédoublonnage).
5. Rapprochement automatique activité importée ↔ plan FuelPilot du jour
   → calcul précis « g/h réellement tenus » pour le profil digestif.
