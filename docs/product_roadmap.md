# Roadmap produit

## MVP 1 — Fondation (ce dépôt) ✅

- Profil athlète complet (tolérance digestive, préférences, marques)
- Création d'activité + recommandation g/h rule-based
- Plan nutritionnel : timeline produits, total, moyenne, liste à emporter
- Notifications locales pendant l'activité (Pris / +5 min / Ignorer)
- Écran « activité en cours » : temps, prochaine prise, retard, prise manuelle
- Feedback post-activité + profil digestif rule-based
- Bibliothèque de produits mockée (Maurten, SIS, Neversecond, Precision Fuel…)

## MVP 2 — Données réelles (en cours)

- ✅ Import Strava (OAuth2, API officielle) — connexion + import dédupliqué
- ✅ Import de fichiers GPX (durée, distance, D+ ; FIT à venir, nécessite le SDK Garmin)
- ✅ Historique enrichi : bilan plan prévu vs prises réelles (adhérence %, verdict)
- ✅ Recommandations personnalisées : le moteur consomme le profil digestif
  (`recommended_next_carbs_per_hour`, borné à [50 %, 115 %] du générique)
- ⬜ Import FIT
- ⬜ Compte des produits réellement consommés → inventaire/liste de courses
- ⬜ Chiffrement des tokens OAuth (avant toute prod)

## MVP 3 — La montre

- Intégration Garmin (Activity API + Health API) et Suunto (Partner API)
  *sous réserve d'approbation partenaire — dossiers à déposer dès MVP 2*
- COROS si l'accès API est obtenu
- Export du plan vers la montre (SuuntoPlus Guides, Connect IQ)
- Notifications de prise au poignet
- Synchronisation automatique post-activité (webhooks)
- Adaptation en temps réel : recalage du plan si l'allure réelle dévie

## MVP 4 — Intelligence

- Prédiction de tolérance glucidique par athlète (features : historique
  digestif, chaleur, intensité, produits) — le contrat
  `analyze(outcomes) -> DigestiveAnalysis` est déjà le point de greffe
- Stratégie de course selon le parcours (GPX) : prises calées **avant les
  montées**, gestion des ravitos réels de la course
- Caféine optimisée (timing par rapport à l'heure de départ et la durée)
- Modèle sodium/hydratation avancé (taux de sudation, tests de sueur)
- Plans multi-segments pour triathlon (vélo ≠ course)

## Modèle économique (pistes)

- Freemium : planification simple gratuite ; profil digestif intelligent,
  intégrations montres et adaptation temps réel en premium
- B2B2C : entraîneurs et plans d'entraînement (multi-athlètes)
- Partenariats marques nutrition (bibliothèque sponsorisée, affiliation)
