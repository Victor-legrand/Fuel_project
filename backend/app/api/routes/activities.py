"""Activités : création, génération de plan, suivi en cours d'effort, feedback."""

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status
from sqlmodel import Session, select

from app.api.deps import CurrentUser, SessionDep
from app.models.entities import (
    Activity,
    ActivityFeedback,
    AthleteProfile,
    FuelingEvent,
    FuelingPlan,
    IntakeLog,
    Product,
)
from app.models.enums import ActivityStatus, FuelingEventStatus, ProductType
from app.schemas.schemas import (
    ActivityCreate,
    ActivityOut,
    ActivitySummaryOut,
    ConfirmRequest,
    DelayRequest,
    FeedbackCreate,
    FuelingEventOut,
    FuelingPlanOut,
    ManualIntakeRequest,
    PlanSummary,
)
from app.services.activity_summary import build_summary
from app.services.digestive_profile import recompute_user_digestive_profile
from app.services.nutrition_engine import ActivityInput, AthleteInput, compute_recommendation
from app.services.plan_generator import generate_plan

router = APIRouter(prefix="/activities", tags=["activities"])


# ------------------------------------------------------------------- helpers


def _get_owned_activity(session: Session, user_id: int, activity_id: int) -> Activity:
    activity = session.get(Activity, activity_id)
    if activity is None or activity.user_id != user_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Activité introuvable")
    return activity


def _get_plan(session: Session, activity_id: int) -> FuelingPlan | None:
    return session.exec(
        select(FuelingPlan).where(FuelingPlan.activity_id == activity_id)
    ).first()


def _get_owned_event(session: Session, plan: FuelingPlan | None, event_id: int) -> FuelingEvent:
    event = session.get(FuelingEvent, event_id)
    if event is None or plan is None or event.plan_id != plan.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Prise introuvable")
    return event


def _plan_out(session: Session, plan: FuelingPlan) -> FuelingPlanOut:
    events = session.exec(
        select(FuelingEvent).where(FuelingEvent.plan_id == plan.id).order_by(FuelingEvent.minute)
    ).all()
    gel_count = 0
    to_carry: dict[str, int] = {}
    for e in events:
        product = session.get(Product, e.product_id) if e.product_id else None
        if product and product.type == ProductType.gel:
            gel_count += 1
        to_carry[e.product_name] = to_carry.get(e.product_name, 0) + 1
    activity = session.get(Activity, plan.activity_id)
    duration_h = activity.planned_duration_min / 60 if activity else 1
    total = sum(e.carbs_g for e in events)
    return FuelingPlanOut(
        id=plan.id,
        carbs_per_hour=plan.carbs_per_hour,
        total_carbs=plan.total_carbs,
        hydration_note=plan.hydration_note,
        sodium_note=plan.sodium_note,
        explanation=plan.explanation,
        warnings=plan.warnings,
        events=[FuelingEventOut(**e.model_dump()) for e in events],
        summary=PlanSummary(
            total_carbs=total,
            avg_carbs_per_hour=round(total / duration_h, 1),
            gel_count=gel_count,
            products_to_carry=to_carry,
        ),
    )


def _elapsed_minute(activity: Activity) -> int:
    if activity.started_at is None:
        return 0
    started = activity.started_at
    if started.tzinfo is None:
        started = started.replace(tzinfo=timezone.utc)
    return int((datetime.now(timezone.utc) - started).total_seconds() // 60)


# ---------------------------------------------------------------------- CRUD


@router.post("", response_model=ActivityOut, status_code=status.HTTP_201_CREATED)
def create_activity(body: ActivityCreate, user: CurrentUser, session: SessionDep) -> ActivityOut:
    activity = Activity(**body.model_dump(), user_id=user.id)
    session.add(activity)
    session.commit()
    session.refresh(activity)
    return ActivityOut(**activity.model_dump())


@router.get("", response_model=list[ActivityOut])
def list_activities(user: CurrentUser, session: SessionDep) -> list[ActivityOut]:
    activities = session.exec(
        select(Activity).where(Activity.user_id == user.id).order_by(Activity.created_at.desc())
    ).all()
    return [ActivityOut(**a.model_dump()) for a in activities]


@router.get("/{activity_id}", response_model=ActivityOut)
def get_activity(activity_id: int, user: CurrentUser, session: SessionDep) -> ActivityOut:
    activity = _get_owned_activity(session, user.id, activity_id)
    return ActivityOut(**activity.model_dump())


@router.get("/{activity_id}/summary", response_model=ActivitySummaryOut)
def get_activity_summary(
    activity_id: int, user: CurrentUser, session: SessionDep
) -> ActivitySummaryOut:
    """Bilan : plan prévu vs prises réelles."""
    activity = _get_owned_activity(session, user.id, activity_id)
    summary = build_summary(session, activity)
    return ActivitySummaryOut(**summary.__dict__)


@router.get("/{activity_id}/plan", response_model=FuelingPlanOut)
def get_plan(activity_id: int, user: CurrentUser, session: SessionDep) -> FuelingPlanOut:
    _get_owned_activity(session, user.id, activity_id)
    plan = _get_plan(session, activity_id)
    if plan is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Aucun plan généré pour cette activité")
    return _plan_out(session, plan)


# ------------------------------------------------------- plan & déroulé live


@router.post("/{activity_id}/generate-plan", response_model=FuelingPlanOut)
def generate_activity_plan(activity_id: int, user: CurrentUser, session: SessionDep) -> FuelingPlanOut:
    activity = _get_owned_activity(session, user.id, activity_id)
    profile = session.exec(
        select(AthleteProfile).where(AthleteProfile.user_id == user.id)
    ).first() or AthleteProfile(user_id=user.id)

    # Le profil digestif personnalise la cible : c'est la boucle
    # d'apprentissage du produit (feedback -> profil -> prochain plan).
    digestive = recompute_user_digestive_profile(session, user.id)

    # 1. Recommandation (g/h, créneaux) par le moteur nutritionnel.
    recommendation = compute_recommendation(
        AthleteInput(
            level=profile.level,
            digestive_tolerance=profile.digestive_tolerance,
            weight_kg=profile.weight_kg,
            recommended_gph=digestive.recommended_next_carbs_per_hour,
        ),
        ActivityInput(
            sport=activity.sport,
            duration_min=activity.planned_duration_min,
            intensity=activity.intensity,
            temperature_c=activity.temperature_c,
            humidity_pct=activity.humidity_pct,
            elevation_gain_m=activity.elevation_gain_m,
            has_aid_stations=activity.has_aid_stations,
        ),
    )

    # 2. Affectation de produits concrets aux créneaux.
    products = session.exec(
        select(Product).where(
            (Product.created_by_user_id == None) | (Product.created_by_user_id == user.id)  # noqa: E711
        )
    ).all()
    generated = generate_plan(
        slots=recommendation.fueling_slots,
        products=list(products),
        preference=profile.nutrition_preference,
        sport=activity.sport,
        duration_min=activity.planned_duration_min,
        has_aid_stations=activity.has_aid_stations,
        weight_kg=profile.weight_kg,
        preferred_brands=profile.preferred_brands,
    )

    # 3. Persistance (regénérer remplace l'ancien plan).
    old_plan = _get_plan(session, activity_id)
    if old_plan is not None:
        for event in session.exec(select(FuelingEvent).where(FuelingEvent.plan_id == old_plan.id)):
            session.delete(event)
        session.delete(old_plan)
        session.commit()

    plan = FuelingPlan(
        activity_id=activity_id,
        carbs_per_hour=recommendation.carbs_per_hour,
        total_carbs=recommendation.total_carbs,
        hydration_note=recommendation.hydration_note,
        sodium_note=recommendation.sodium_note,
        explanation=recommendation.explanation,
        warnings=recommendation.warnings,
    )
    session.add(plan)
    session.commit()
    session.refresh(plan)

    for e in generated.events:
        session.add(
            FuelingEvent(
                plan_id=plan.id,
                product_id=e.product.id,
                minute=e.minute,
                product_name=f"{e.product.brand} {e.product.name}",
                carbs_g=e.carbs_g,
                caffeine_mg=e.caffeine_mg,
                instruction=e.instruction,
                reason=e.reason,
            )
        )
    session.commit()
    return _plan_out(session, plan)


@router.post("/{activity_id}/start", response_model=ActivityOut)
def start_activity(activity_id: int, user: CurrentUser, session: SessionDep) -> ActivityOut:
    activity = _get_owned_activity(session, user.id, activity_id)
    if activity.status == ActivityStatus.in_progress:
        raise HTTPException(status.HTTP_409_CONFLICT, "Activité déjà en cours")
    activity.status = ActivityStatus.in_progress
    activity.started_at = datetime.now(timezone.utc)
    session.add(activity)
    session.commit()
    session.refresh(activity)
    return ActivityOut(**activity.model_dump())


@router.post("/{activity_id}/fueling-events/{event_id}/confirm", response_model=FuelingEventOut)
def confirm_event(
    activity_id: int,
    event_id: int,
    user: CurrentUser,
    session: SessionDep,
    body: ConfirmRequest | None = None,
) -> FuelingEventOut:
    activity = _get_owned_activity(session, user.id, activity_id)
    event = _get_owned_event(session, _get_plan(session, activity_id), event_id)

    minute = body.minute if body and body.minute is not None else (
        _elapsed_minute(activity) if activity.started_at else event.minute
    )
    event.status = FuelingEventStatus.taken
    event.actual_minute = minute
    session.add(event)
    session.add(
        IntakeLog(
            activity_id=activity_id,
            fueling_event_id=event.id,
            product_id=event.product_id,
            minute=minute,
            carbs_g=event.carbs_g,
            caffeine_mg=event.caffeine_mg,
            source="planned",
        )
    )
    session.commit()
    session.refresh(event)
    return FuelingEventOut(**event.model_dump())


@router.post("/{activity_id}/fueling-events/{event_id}/delay", response_model=FuelingEventOut)
def delay_event(
    activity_id: int,
    event_id: int,
    user: CurrentUser,
    session: SessionDep,
    body: DelayRequest | None = None,
) -> FuelingEventOut:
    _get_owned_activity(session, user.id, activity_id)
    event = _get_owned_event(session, _get_plan(session, activity_id), event_id)
    delay = body.minutes if body else 5
    event.minute += delay
    event.status = FuelingEventStatus.delayed
    session.add(event)
    session.commit()
    session.refresh(event)
    return FuelingEventOut(**event.model_dump())


@router.post("/{activity_id}/fueling-events/{event_id}/skip", response_model=FuelingEventOut)
def skip_event(
    activity_id: int, event_id: int, user: CurrentUser, session: SessionDep
) -> FuelingEventOut:
    _get_owned_activity(session, user.id, activity_id)
    event = _get_owned_event(session, _get_plan(session, activity_id), event_id)
    event.status = FuelingEventStatus.skipped
    session.add(event)
    session.commit()
    session.refresh(event)
    return FuelingEventOut(**event.model_dump())


@router.post("/{activity_id}/intake", status_code=status.HTTP_201_CREATED)
def add_manual_intake(
    activity_id: int, body: ManualIntakeRequest, user: CurrentUser, session: SessionDep
) -> dict:
    """Prise manuelle hors plan (ex. banane attrapée à un ravito)."""
    _get_owned_activity(session, user.id, activity_id)
    log = IntakeLog(
        activity_id=activity_id,
        product_id=body.product_id,
        minute=body.minute,
        carbs_g=body.carbs_g,
        caffeine_mg=body.caffeine_mg,
        source="manual",
    )
    session.add(log)
    session.commit()
    return {"ok": True, "intake_id": log.id}


# ------------------------------------------------------------------ feedback


@router.post("/{activity_id}/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    activity_id: int, body: FeedbackCreate, user: CurrentUser, session: SessionDep
) -> dict:
    activity = _get_owned_activity(session, user.id, activity_id)

    existing = session.exec(
        select(ActivityFeedback).where(ActivityFeedback.activity_id == activity_id)
    ).first()
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT, "Feedback déjà enregistré")

    feedback = ActivityFeedback(activity_id=activity_id, **body.model_dump())
    session.add(feedback)

    activity.status = ActivityStatus.completed
    if activity.completed_at is None:
        activity.completed_at = datetime.now(timezone.utc)
    session.add(activity)
    session.commit()

    # Le feedback alimente immédiatement le profil digestif.
    recompute_user_digestive_profile(session, user.id)

    return {"ok": True, "feedback_id": feedback.id}
