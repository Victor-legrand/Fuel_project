"""Bilan post-activité : comparaison plan prévu vs prises réelles."""

from dataclasses import dataclass
from datetime import datetime, timezone

from sqlmodel import Session, select

from app.models.entities import Activity, FuelingEvent, FuelingPlan, IntakeLog
from app.models.enums import FuelingEventStatus


@dataclass
class ActivitySummary:
    # Prévu
    planned_carbs_per_hour: float | None
    planned_total_carbs: float | None
    planned_events: int
    # Réel
    actual_total_carbs: float
    actual_carbs_per_hour: float | None
    duration_min: int
    events_taken: int
    events_skipped: int
    events_delayed: int
    manual_intakes: int
    # Écart
    adherence_pct: float | None  # % de l'objectif glucidique atteint
    verdict: str


def _real_duration_min(activity: Activity) -> int:
    if activity.started_at and activity.completed_at:
        start, end = activity.started_at, activity.completed_at
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        real = (end - start).total_seconds() / 60
        if real >= 20:
            return round(real)
    return activity.planned_duration_min


def build_summary(session: Session, activity: Activity) -> ActivitySummary:
    plan = session.exec(
        select(FuelingPlan).where(FuelingPlan.activity_id == activity.id)
    ).first()
    events = (
        session.exec(select(FuelingEvent).where(FuelingEvent.plan_id == plan.id)).all()
        if plan
        else []
    )
    intakes = session.exec(
        select(IntakeLog).where(IntakeLog.activity_id == activity.id)
    ).all()

    duration_min = _real_duration_min(activity)
    actual_total = sum(i.carbs_g for i in intakes)
    actual_gph = round(actual_total / (duration_min / 60), 1) if duration_min else None

    taken = sum(1 for e in events if e.status == FuelingEventStatus.taken)
    skipped = sum(1 for e in events if e.status == FuelingEventStatus.skipped)
    delayed = sum(1 for e in events if e.status == FuelingEventStatus.delayed)
    manual = sum(1 for i in intakes if i.source == "manual")

    adherence = None
    if plan and plan.total_carbs:
        adherence = round(100 * actual_total / plan.total_carbs)

    # Verdict lisible pour l'écran bilan.
    if plan is None:
        verdict = "Activité sans plan nutritionnel (importée ou libre)."
    elif adherence is None or actual_total == 0:
        verdict = "Aucune prise enregistrée : pense à confirmer tes prises pendant l'effort."
    elif adherence >= 90:
        verdict = "Plan très bien suivi 👌 — ton feedback affine ton profil digestif."
    elif adherence >= 70:
        verdict = (
            "Plan globalement suivi. Regarde quelles prises ont été sautées "
            "et pourquoi (moment, produit, terrain)."
        )
    else:
        verdict = (
            "Apport bien en dessous du plan. Si c'était volontaire (inconfort), "
            "ton profil digestif va ajuster la prochaine cible à la baisse."
        )

    return ActivitySummary(
        planned_carbs_per_hour=plan.carbs_per_hour if plan else None,
        planned_total_carbs=plan.total_carbs if plan else None,
        planned_events=len(events),
        actual_total_carbs=actual_total,
        actual_carbs_per_hour=actual_gph,
        duration_min=duration_min,
        events_taken=taken,
        events_skipped=skipped,
        events_delayed=delayed,
        manual_intakes=manual,
        adherence_pct=adherence,
        verdict=verdict,
    )
