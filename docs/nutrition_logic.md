# Logique nutritionnelle

Tout est implémenté dans `backend/app/services/` :
- `nutrition_engine.py` — cible g/h, créneaux de prise, notes hydratation/sodium
- `plan_generator.py` — choix des produits concrets
- `digestive_profile.py` — analyse des feedbacks

**Rule-based volontairement.** Chaque règle est lisible, testée et sourcée sur
les recommandations classiques de nutrition d'endurance. C'est la base saine
avant toute personnalisation algorithmique (MVP 4).

## 1. Cible de glucides par heure

### Base par durée × intensité

| Durée | Facile | Modérée | Course | Compétition |
|---|---|---|---|---|
| < 1 h | 0 | 20 | 30 | 30 |
| 1–2 h | 30 | 45 | 55 | 60 |
| 2–4 h | 60 | 70 | 80 | 90 |
| > 4 h | 70 | 80 | 90 | 100 |

### Modificateurs (dans l'ordre d'application)

1. **Vélo / gravel : ×1,10** — position assise et absence d'impacts = meilleure
   tolérance digestive qu'en course à pied.
2. **Avancé/élite + tolérance bonne/très bonne + effort ≥ 2 h : +10 g/h** —
   le « gut training » permet de monter jusqu'à 100–120 g/h.
3. **Personnalisation par le profil digestif** — si l'athlète a un historique,
   la cible `recommended_next_carbs_per_hour` du profil digestif remplace la
   cible générique pour les sorties ≥ 90 min. Garde-fous : bornée à
   **[50 %, 115 %]** de la cible générique (un historique maigre ne doit pas
   effondrer le plan, et on ne dépasse jamais largement la physiologie de
   l'effort du jour). Les plafonds suivants s'appliquent toujours après.
4. **Plafond de tolérance digestive** (dur) :
   faible → 50, moyenne → 75, bonne → 95, très bonne → 120.
   Tolérance faible ⇒ avertissement de progression graduelle.
5. **Course/trail intense hors élite : plafond 90 g/h** — éviter les débits
   extrêmes quand l'estomac subit les impacts.
6. **Chaleur** : ≥ 32 °C ⇒ plafond 80 g/h ; ≥ 27 °C ⇒ plafond 90 g/h.
   On n'augmente jamais les glucides avec la chaleur : on augmente l'eau
   et le sodium.

Le résultat est arrondi au multiple de 5.

## 2. Créneaux de prise (fueling slots)

- **Taille unitaire cible** : 25 g (course/trail), 30 g (triathlon), 35 g (vélo).
- **Intervalle** = `60 × taille / cible g/h`, borné à **[15, 45] min**
  (ni prises massives espacées, ni grignotage permanent) ; la taille de prise
  est recalculée après bornage.
- **Première prise** : 20 min (vélo) ou 25 min (course) — il faut alimenter
  *avant* la faim, les glucides mettent 15–20 min à être disponibles.
- **Dernière prise** : au plus tard 15 min avant la fin (inutile après).
- Effort < 45 min ou cible 0 g/h ⇒ aucun créneau.
- Trail avec ≥ 1000 m de D+ ⇒ avertissement : caler les prises 10–15 min
  **avant** les grosses montées (v1 : conseil ; MVP 4 : placement automatique
  selon le profil du parcours).

## 3. Affectation des produits (plan generator)

Contraintes, dans l'ordre :

- **Caféine** : jamais avant 60 min d'effort ; total plafonné à ~3 mg/kg
  (200 mg si poids inconnu).
- **Prise unitaire ≤ 45 g** de glucides.
- **Préférence nutritionnelle** : ordre de priorité des types
  (ex. `mixed` = gel → boisson → barre → compote → ravito).
- **Préférence « mixte » : max 2 gels consécutifs**, ensuite le générateur
  force un autre type.
- **Ravitos présents** : vraie nourriture (banane…) privilégiée aux points
  intermédiaires (1 créneau sur 3).
- **Marques préférées** passées en tête des candidats.
- À contrainte égale, produit dont les glucides sont **les plus proches de la
  cible du créneau**.

Sorties : timeline (minute, produit, instruction, raison), total, moyenne g/h,
nombre de gels, liste de courses (« 3 × Maurten Gel 100… »).

## 4. Profil digestif (v1 rule-based)

Entrée : pour chaque activité terminée avec feedback — g/h réellement ingérés
(IntakeLog), durée, troubles digestifs, nausées, crampes, coup de mou, produits
bien/mal tolérés.

- **Score de tolérance (0–100)** : base 50 ; chaque sortie ajuste le score
  (pondération décroissante avec l'ancienneté). Sortie « propre » à haut débit
  ⇒ bonus ; troubles ⇒ malus (léger −5, moyen −15, fort −30, nausées −10).
  Le coup de mou pèse peu : c'est souvent de la *sous*-alimentation.
- **Débit max bien toléré** : meilleur g/h sur une sortie propre ≥ 90 min.
- **Progression prudente** : dernière sortie propre ⇒ « max toléré + 5 g/h »
  (plafond 120). Dernière sortie avec troubles ⇒ redescendre à 85 % du dernier
  débit, puis +5 g/h par sortie propre.
- **Produits** : problématique dès 1 signalement négatif ; toléré s'il est
  signalé positif et jamais négatif.

Exemple de sortie : *« Tu as bien toléré 65 g/h. Pour ta prochaine sortie
longue, tu peux tester 70 g/h. »*

### Extension future (sans casser l'API)

`analyze(outcomes: list[ActivityOutcome]) -> DigestiveAnalysis` est le seul
point d'entrée. Remplacer son implémentation par un modèle appris (features :
débit, durée, chaleur, produits, historique) ne change ni les routes ni le
mobile.
