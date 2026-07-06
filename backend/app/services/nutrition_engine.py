"""Moteur de recommandation nutritionnelle — 100 % rule-based.

Ce module est volontairement SANS dépendance à la base de données :
il prend des valeurs simples en entrée et retourne une recommandation
structurée. C'est le module à faire évoluer vers de la personnalisation
avancée (et plus tard du ML) sans toucher au reste du backend.

Références scientifiques simplifiées derrière les règles :
- < 60 min : les glucides exogènes apportent peu ; 0-30 g/h suffit.
- 1-2 h : 30-60 g/h (glucose seul assimilable ~60 g/h max).
- 2-4 h : 60-90 g/h (mélanges glucose:fructose nécessaires au-delà de 60).
- > 4 h : 70-100 g/h, jusqu'à 120 g/h pour des athlètes entraînés au
  "gut training" (élite/avancé + bonne tolérance).
- Le vélo tolère des débits plus élevés que la course (moins d'impacts
  mécaniques sur le système digestif).
"""

from dataclasses import dataclass, field

from app.models.enums import DigestiveTolerance, Intensity, Level, Sport


@dataclass
class AthleteInput:
    level: Level = Level.intermediate
    digestive_tolerance: DigestiveTolerance = DigestiveTolerance.medium
    weight_kg: float | None = None
    # Cible g/h issue du profil digestif (gut training). Si présente, elle
    # personnalise la recommandation pour les sorties longues.
    recommended_gph: float | None = None


@dataclass
class ActivityInput:
    sport: Sport = Sport.running
    duration_min: int = 60
    intensity: Intensity = Intensity.moderate
    temperature_c: float | None = None
    humidity_pct: float | None = None
    elevation_gain_m: float | None = None
    has_aid_stations: bool = False


@dataclass
class FuelingSlot:
    """Créneau de prise, avant affectation d'un produit concret."""

    minute: int
    target_carbs_g: float
    reason: str


@dataclass
class Recommendation:
    carbs_per_hour: float
    total_carbs: float
    hydration_note: str
    sodium_note: str
    fueling_slots: list[FuelingSlot]
    warnings: list[str] = field(default_factory=list)
    explanation: str = ""


# Plafonds de débit glucidique par tolérance digestive déclarée.
# Une tolérance faible démarre bas : le "gut training" fera monter ce plafond.
TOLERANCE_CAP = {
    DigestiveTolerance.low: 50,
    DigestiveTolerance.medium: 75,
    DigestiveTolerance.good: 95,
    DigestiveTolerance.very_good: 120,
}

# Taille cible d'une prise unitaire (g de glucides) selon le sport.
# En course à pied, des prises plus petites et plus fréquentes limitent
# les troubles digestifs liés aux impacts.
EVENT_SIZE_BY_SPORT = {
    Sport.running: 25,
    Sport.trail: 25,
    Sport.triathlon: 30,
    Sport.cycling: 35,
    Sport.gravel: 35,
}

HOT_TEMPERATURE_C = 27
VERY_HOT_TEMPERATURE_C = 32
BIG_CLIMB_M = 1000


def _base_target(duration_min: int, intensity: Intensity) -> float:
    """Cible g/h de départ selon la durée et l'intensité (règles de base)."""
    if duration_min < 60:
        return {
            Intensity.easy: 0,
            Intensity.moderate: 20,
            Intensity.race: 30,
            Intensity.competition: 30,
        }[intensity]
    if duration_min <= 120:
        return {
            Intensity.easy: 30,
            Intensity.moderate: 45,
            Intensity.race: 55,
            Intensity.competition: 60,
        }[intensity]
    if duration_min <= 240:
        return {
            Intensity.easy: 60,
            Intensity.moderate: 70,
            Intensity.race: 80,
            Intensity.competition: 90,
        }[intensity]
    # > 4 h
    return {
        Intensity.easy: 70,
        Intensity.moderate: 80,
        Intensity.race: 90,
        Intensity.competition: 100,
    }[intensity]


def _round5(value: float) -> float:
    return round(value / 5) * 5


def compute_recommendation(athlete: AthleteInput, activity: ActivityInput) -> Recommendation:
    warnings: list[str] = []
    explanation_parts: list[str] = []

    target = _base_target(activity.duration_min, activity.intensity)
    explanation_parts.append(
        f"Pour {activity.duration_min} min d'effort à intensité "
        f"« {activity.intensity.value} », la base est {target:.0f} g/h."
    )

    # --- Sport : le vélo tolère un débit plus élevé que la course à pied.
    if activity.sport in (Sport.cycling, Sport.gravel) and target > 0:
        target *= 1.10
        explanation_parts.append("À vélo, la tolérance digestive est meilleure : +10 %.")

    # --- Niveau : un athlète avancé/élite entraîné peut viser plus haut.
    if (
        athlete.level in (Level.advanced, Level.elite)
        and athlete.digestive_tolerance in (DigestiveTolerance.good, DigestiveTolerance.very_good)
        and activity.duration_min >= 120
    ):
        target += 10
        explanation_parts.append(
            "Athlète expérimenté avec bonne tolérance : la cible est relevée de 10 g/h "
            "(jusqu'à 100-120 g/h possible avec du gut training)."
        )

    # --- Personnalisation : cible issue du profil digestif.
    # Le profil digestif recommande une progression prudente (« tu as bien
    # toléré 65 g/h, teste 70 »). On l'applique aux sorties ≥ 90 min, mais
    # bornée à [50 %, 115 %] de la cible générique : un historique trop maigre
    # (peu de prises loggées) ne doit pas effondrer le plan, et on ne dépasse
    # jamais largement la physiologie de l'effort du jour.
    if athlete.recommended_gph is not None and activity.duration_min >= 90 and target > 0:
        lo, hi = target * 0.5, target * 1.15
        personalized = min(max(athlete.recommended_gph, lo), hi)
        if personalized != target:
            explanation_parts.append(
                f"Cible ajustée à {personalized:.0f} g/h d'après ton profil digestif "
                "(progression prudente basée sur tes sorties précédentes)."
            )
        target = personalized

    # --- Tolérance digestive : plafond dur.
    cap = TOLERANCE_CAP[athlete.digestive_tolerance]
    if target > cap:
        target = cap
        if athlete.digestive_tolerance == DigestiveTolerance.low:
            warnings.append(
                "Tolérance digestive faible : cible volontairement limitée à "
                f"{cap} g/h. Augmente progressivement sortie après sortie (gut training)."
            )
        else:
            explanation_parts.append(
                f"Cible plafonnée à {cap} g/h selon ta tolérance digestive actuelle."
            )

    # --- Course à pied intense : éviter les débits extrêmes (impacts).
    if (
        activity.sport in (Sport.running, Sport.trail)
        and activity.intensity in (Intensity.race, Intensity.competition)
        and athlete.level not in (Level.advanced, Level.elite)
        and target > 90
    ):
        target = 90
        explanation_parts.append(
            "Course à pied intense : cible limitée à 90 g/h pour préserver l'estomac."
        )

    # --- Chaleur : priorité à l'hydratation/sodium, pas d'escalade glucidique.
    hot = activity.temperature_c is not None and activity.temperature_c >= HOT_TEMPERATURE_C
    very_hot = activity.temperature_c is not None and activity.temperature_c >= VERY_HOT_TEMPERATURE_C
    if very_hot and target > 80:
        target = 80
        warnings.append(
            "Forte chaleur : cible glucidique réduite à 80 g/h. "
            "L'estomac tolère moins bien les glucides quand il fait très chaud."
        )
    elif hot and target > 90:
        target = 90
        warnings.append("Chaleur : cible glucidique plafonnée à 90 g/h.")

    target = _round5(max(target, 0))
    duration_h = activity.duration_min / 60
    total = round(target * duration_h)

    # --- Notes hydratation / sodium
    if very_hot:
        hydration_note = (
            "Vise 700-900 ml d'eau par heure. Privilégie une boisson pour diluer "
            "les glucides et bois de petites gorgées régulières."
        )
        sodium_note = (
            "Chaleur forte : vise 600-1000 mg de sodium par heure "
            "(boisson électrolytes ou capsules de sel)."
        )
    elif hot:
        hydration_note = "Vise 600-750 ml d'eau par heure, en petites gorgées régulières."
        sodium_note = "Vise 500-800 mg de sodium par heure avec la chaleur."
    else:
        hydration_note = "Vise 400-600 ml d'eau par heure selon ta soif et ta sudation."
        sodium_note = (
            "300-600 mg de sodium par heure suffisent en conditions tempérées."
            if activity.duration_min >= 120
            else "Pas de besoin particulier en sodium sur cette durée."
        )

    # --- Avertissements complémentaires
    if activity.duration_min >= 240 and athlete.digestive_tolerance == DigestiveTolerance.low:
        warnings.append(
            "Effort très long avec tolérance faible : teste impérativement cette "
            "stratégie à l'entraînement avant une course."
        )
    if (
        activity.sport == Sport.trail
        and activity.elevation_gain_m
        and activity.elevation_gain_m >= BIG_CLIMB_M
    ):
        warnings.append(
            f"Trail avec {activity.elevation_gain_m:.0f} m de D+ : anticipe les prises "
            "10-15 min AVANT les grosses montées — manger dans une pente raide est difficile."
        )
    if activity.humidity_pct is not None and activity.humidity_pct >= 75 and hot:
        warnings.append(
            "Chaleur humide : la sudation est moins efficace, sois strict sur l'hydratation."
        )

    slots = _build_fueling_slots(target, activity)

    explanation_parts.append(
        f"Objectif final : {target:.0f} g/h, soit ≈ {total} g de glucides au total."
    )
    if slots:
        explanation_parts.append(
            f"Première prise à {slots[0].minute} min : il faut alimenter AVANT "
            "l'apparition de la faim ou du coup de mou."
        )

    return Recommendation(
        carbs_per_hour=target,
        total_carbs=total,
        hydration_note=hydration_note,
        sodium_note=sodium_note,
        fueling_slots=slots,
        warnings=warnings,
        explanation=" ".join(explanation_parts),
    )


def _build_fueling_slots(target_gph: float, activity: ActivityInput) -> list[FuelingSlot]:
    """Découpe l'objectif horaire en créneaux de prise réguliers.

    Contraintes :
    - intervalle entre prises borné à [15, 45] min (ni trop massif, ni trop espacé)
    - première prise à 20-30 min (plus tôt à vélo, où manger est facile)
    - dernière prise au moins ~15 min avant la fin (inutile plus tard)
    """
    if target_gph <= 0 or activity.duration_min < 45:
        return []

    event_size = EVENT_SIZE_BY_SPORT[activity.sport]
    interval = 60 * event_size / target_gph

    # Borne l'intervalle, puis recalcule la taille de prise correspondante.
    interval = max(15, min(45, interval))
    event_size = round(target_gph * interval / 60)

    first_minute = 20 if activity.sport in (Sport.cycling, Sport.gravel) else 25
    last_useful_minute = activity.duration_min - 15

    slots: list[FuelingSlot] = []
    minute = first_minute
    while minute <= last_useful_minute:
        if not slots:
            reason = (
                "Commencer tôt, avant l'apparition de la faim : les glucides mettent "
                "15-20 min à être disponibles."
            )
        elif minute > activity.duration_min * 0.7:
            reason = "Dernier tiers de l'effort : maintenir l'apport pour éviter le coup de mou."
        else:
            reason = f"Maintenir un apport régulier d'environ {target_gph:.0f} g/h."
        slots.append(FuelingSlot(minute=round(minute), target_carbs_g=event_size, reason=reason))
        minute += interval

    return slots
