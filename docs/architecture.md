# Architecture

## Vue d'ensemble

```
┌─────────────────────────┐        ┌──────────────────────────────┐
│  Mobile (Expo / RN)     │  HTTP  │  Backend (FastAPI)           │
│                         │ ─────► │                              │
│  expo-router (écrans)   │  JWT   │  api/routes/   (endpoints)   │
│  zustand (état)         │        │  services/     (métier)      │
│  expo-notifications     │        │  integrations/ (montres)     │
│  (rappels locaux)       │        │  models/       (SQLModel)    │
└─────────────────────────┘        └──────────────┬───────────────┘
                                                  │
                                          PostgreSQL / SQLite
```

## Backend (`/backend`)

```
app/
├── main.py            Point d'entrée FastAPI (lifespan : create_all + seed)
├── core/              config (pydantic-settings), sécurité (JWT, bcrypt)
├── db/                engine/session SQLModel, seed produits
├── models/            enums + entités (User, Activity, FuelingPlan…)
├── schemas/           Pydantic entrées/sorties API
├── api/
│   ├── deps.py        SessionDep, CurrentUser (auth Bearer)
│   └── routes/        auth, users, products, activities, digestive, integrations
├── services/          ⭐ le cœur métier, SANS dépendance HTTP
│   ├── nutrition_engine.py    recommandation g/h + créneaux (pur, sans DB)
│   ├── plan_generator.py      affectation de produits concrets (pur, sans DB)
│   └── digestive_profile.py   analyse rule-based des feedbacks
└── integrations/      couche abstraite montres/plateformes (mocks au MVP)
```

### Principes de conception

1. **Le moteur nutritionnel est pur.** `nutrition_engine.py` et
   `plan_generator.py` prennent des dataclasses simples et ne touchent ni la
   DB ni HTTP. On peut les tester exhaustivement, les faire évoluer vers de la
   personnalisation avancée, ou les extraire en microservice sans rien casser.

2. **Séparation recommandation / plan.** Le moteur produit des *créneaux*
   (minute + grammes cibles + raison) ; le générateur y affecte des *produits*
   selon les contraintes (caféine, variété, préférences). Les deux évoluent
   indépendamment.

3. **Le profil digestif est recalculable.** Il est dérivé entièrement des
   feedbacks stockés : on peut changer l'algorithme et recalculer l'historique
   complet. L'interface (`analyze(outcomes) -> DigestiveAnalysis`) est le point
   de remplacement futur par un modèle appris.

4. **Intégrations derrière une interface.** Tout le code applicatif dépend de
   `IntegrationProviderBase`, jamais d'un SDK concret. Les mocks du MVP seront
   remplacés provider par provider.

### Base de données

- SQLModel (SQLAlchemy + Pydantic). `create_all` au démarrage pour le MVP ;
  **passer à Alembic avant toute prod** (le point d'entrée est prêt :
  `app/db/session.py::init_db`).
- PostgreSQL en cible, SQLite supporté pour le dev rapide et les tests
  (champs JSON compatibles avec les deux).

## Mobile (`/mobile`)

```
app/                       écrans (expo-router, file-based routing)
├── onboarding, (auth)/    accueil, login, register
├── profile-setup          création/édition profil athlète
├── (tabs)/                dashboard, historique, produits, réglages
├── activity/new           création d'activité
├── activity/[id]/         recommendation, plan, live, feedback
└── digestive-profile      score et conseils digestifs
src/
├── api/                   client fetch + endpoints typés
├── store/                 zustand (auth)
├── services/notifications localisation des rappels + actions Pris/+5min/Ignorer
├── components/ui          Button, Card, Segmented, Input, Stat (grosses cibles)
└── theme.ts               couleurs/typo — lisible pendant l'effort
```

- **Notifications locales** : programmées au démarrage de l'activité
  (une par prise). Les actions de la notification appellent directement l'API ;
  l'écran « live » reste la source de vérité et permet de resynchroniser.
- **État serveur simple** : refetch au focus (`useFocusEffect`). Introduire
  TanStack Query quand les besoins de cache grandiront.

## Décisions & dettes assumées (MVP)

| Choix | Raison | Évolution prévue |
|---|---|---|
| `create_all` sans migrations | vitesse MVP | Alembic |
| JWT 30 j sans refresh token | simplicité | refresh + rotation |
| Recalcul digestif à chaque GET | trivial à cette échelle | job async si besoin |
| Notifications locales seulement | pas d'accès montres | Connect IQ / SuuntoPlus (MVP 3) |
| CORS `*` | dev | liste d'origines en prod |
