"""Profil digestif intelligent — v1 rule-based.

Principe : après chaque activité avec feedback, on recalcule :
- un score de tolérance glucidique (0-100) ;
- le débit max bien toléré (g/h réellement ingérés sans trouble) ;
- une recommandation de progression prudente (+5 g/h max par palier) ;
- les produits bien / mal tolérés (agrégés sur l'historique).

Volontairement simple et déterministe. L'interface (entrées agrégées ->
DigestiveProfile) est conçue pour être remplacée plus tard par un modèle
appris sans changer les appels.
"""

from dataclasses import dataclass
from datetime import datetime, timezone

from sqlmodel import Session, select

from app.models.enums import GIDistress

# Pénalité de score selon la sévérité des troubles digestifs.
DISTRESS_PENALTY = {
    GIDistress.none: 0,
    GIDistress.light: 5,
    GIDistress.moderate: 15,
    GIDistress.severe: 30,
}

PROGRESSION_STEP_GPH = 5  # progression prudente entre deux sorties
MAX_RECOMMENDED_GPH = 120


@dataclass
class ActivityOutcome:
    """Résumé d'une activité terminée + feedback, pour l'analyse."""

    actual_carbs_per_hour: float  # glucides réellement pris / durée réelle
    duration_min: int
    gi_distress: GIDistress
    nausea: bool
    cramps: bool
    bonk: bool
    energy: int  # 1-5
    well_tolerated_products: list[str]
    poorly_tolerated_products: list[str]


@dataclass
class DigestiveAnalysis:
    carb_tolerance_score: float
    max_well_tolerated_gph: float | None
    recommended_next_gph: float | None
    tolerated_products: list[str]
    problematic_products: list[str]
    advice: str


def _outcome_was_clean(o: ActivityOutcome) -> bool:
    """Une sortie « propre » = aucun trouble digestif notable."""
    return o.gi_distress in (GIDistress.none, GIDistress.light) and not o.nausea


def analyze(outcomes: list[ActivityOutcome]) -> DigestiveAnalysis:
    if not outcomes:
        return DigestiveAnalysis(
            carb_tolerance_score=50,
            max_well_tolerated_gph=None,
            recommended_next_gph=None,
            tolerated_products=[],
            problematic_products=[],
            advice=(
                "Pas encore de données : fais une sortie avec un plan FuelPilot "
                "et remplis le feedback pour construire ton profil digestif."
            ),
        )

    # --- Score : base 50, +/- selon les sorties (les récentes comptent plus).
    score = 50.0
    for i, o in enumerate(reversed(outcomes)):  # index 0 = plus récente
        weight = 1.0 / (1 + i * 0.5)  # pondération décroissante avec l'ancienneté
        delta = 0.0
        if _outcome_was_clean(o):
            # Bien tolérer un débit élevé fait monter le score.
            delta += min(o.actual_carbs_per_hour / 10, 10)
        delta -= DISTRESS_PENALTY[o.gi_distress]
        if o.nausea:
            delta -= 10
        if o.bonk:
            delta -= 3  # coup de mou = souvent sous-alimentation, pas intolérance
        score += delta * weight
    score = max(0, min(100, round(score, 1)))

    # --- Débit max bien toléré : sur des sorties propres d'au moins 90 min.
    clean_long = [o for o in outcomes if _outcome_was_clean(o) and o.duration_min >= 90]
    max_gph = max((o.actual_carbs_per_hour for o in clean_long), default=None)
    if max_gph is not None:
        max_gph = round(max_gph)

    # --- Recommandation de progression prudente.
    last = outcomes[-1]
    if max_gph is not None:
        if _outcome_was_clean(last):
            recommended = min(max_gph + PROGRESSION_STEP_GPH, MAX_RECOMMENDED_GPH)
            advice = (
                f"Tu as bien toléré {max_gph:.0f} g/h. Pour ta prochaine sortie longue, "
                f"tu peux tester {recommended:.0f} g/h."
            )
        else:
            # Troubles sur la dernière sortie : on redescend sous le dernier débit.
            recommended = max(round(last.actual_carbs_per_hour * 0.85), 30)
            advice = (
                "Ta dernière sortie a causé des troubles digestifs. Redescends à "
                f"{recommended:.0f} g/h et remonte progressivement (+{PROGRESSION_STEP_GPH} g/h "
                "par sortie propre)."
            )
    else:
        recommended = None
        advice = (
            "Fais une sortie d'au moins 1 h 30 avec un plan FuelPilot et un feedback "
            "sans trouble pour établir ton débit de référence."
        )

    # --- Produits : tolérés s'ils apparaissent en « bien toléré » sans jamais
    # apparaître en « mal toléré » ; problématiques dès 1 signalement négatif.
    good: dict[str, int] = {}
    bad: dict[str, int] = {}
    for o in outcomes:
        for p in o.well_tolerated_products:
            good[p] = good.get(p, 0) + 1
        for p in o.poorly_tolerated_products:
            bad[p] = bad.get(p, 0) + 1
    problematic = sorted(bad, key=bad.get, reverse=True)
    tolerated = sorted((p for p in good if p not in bad), key=good.get, reverse=True)

    return DigestiveAnalysis(
        carb_tolerance_score=score,
        max_well_tolerated_gph=max_gph,
        recommended_next_gph=recommended,
        tolerated_products=tolerated,
        problematic_products=problematic,
        advice=advice,
    )


# --------------------------------------------------------------- couche DB


def _collect_outcomes(session: Session, user_id: int) -> list[ActivityOutcome]:
    """Reconstruit les ActivityOutcome depuis les activités terminées avec feedback."""
    from app.models.entities import Activity, ActivityFeedback, IntakeLog
    from app.models.enums import ActivityStatus

    activities = session.exec(
        select(Activity)
        .where(Activity.user_id == user_id, Activity.status == ActivityStatus.completed)
        .order_by(Activity.created_at)
    ).all()

    outcomes: list[ActivityOutcome] = []
    for activity in activities:
        feedback = session.exec(
            select(ActivityFeedback).where(ActivityFeedback.activity_id == activity.id)
        ).first()
        if feedback is None:
            continue

        intakes = session.exec(
            select(IntakeLog).where(IntakeLog.activity_id == activity.id)
        ).all()
        total_carbs = sum(i.carbs_g for i in intakes)

        # Durée réelle si dispo, sinon durée planifiée.
        duration_min = activity.planned_duration_min
        if activity.started_at and activity.completed_at:
            # Normalise naïf/aware : SQLite renvoie des datetimes naïfs.
            def _naive(dt: datetime) -> datetime:
                return dt.astimezone(timezone.utc).replace(tzinfo=None) if dt.tzinfo else dt

            real = (_naive(activity.completed_at) - _naive(activity.started_at)).total_seconds() / 60
            if real >= 20:  # ignore les durées aberrantes (test, oubli de stop…)
                duration_min = int(real)

        gph = round(total_carbs / (duration_min / 60), 1) if duration_min else 0
        outcomes.append(
            ActivityOutcome(
                actual_carbs_per_hour=gph,
                duration_min=duration_min,
                gi_distress=feedback.gi_distress,
                nausea=feedback.nausea,
                cramps=feedback.cramps,
                bonk=feedback.bonk,
                energy=feedback.energy,
                well_tolerated_products=feedback.well_tolerated_products,
                poorly_tolerated_products=feedback.poorly_tolerated_products,
            )
        )
    return outcomes


def recompute_user_digestive_profile(session: Session, user_id: int):
    """Recalcule et persiste le profil digestif de l'utilisateur."""
    from app.models.entities import DigestiveProfile

    outcomes = _collect_outcomes(session, user_id)
    analysis = analyze(outcomes)

    profile = session.exec(
        select(DigestiveProfile).where(DigestiveProfile.user_id == user_id)
    ).first()
    if profile is None:
        profile = DigestiveProfile(user_id=user_id)

    profile.carb_tolerance_score = analysis.carb_tolerance_score
    profile.max_well_tolerated_carbs_per_hour = analysis.max_well_tolerated_gph
    profile.recommended_next_carbs_per_hour = analysis.recommended_next_gph
    profile.tolerated_products = analysis.tolerated_products
    profile.problematic_products = analysis.problematic_products
    profile.advice = analysis.advice
    profile.activities_analyzed = len(outcomes)
    profile.updated_at = datetime.now(timezone.utc)

    session.add(profile)
    session.commit()
    session.refresh(profile)
    return profile
