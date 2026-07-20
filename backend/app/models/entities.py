"""Modèles de base de données (SQLModel)."""

from datetime import datetime, timezone

from sqlalchemy import JSON, Column
from sqlmodel import Field, Relationship, SQLModel

from app.models.enums import (
    ActivityGoal,
    ActivityStatus,
    DigestiveTolerance,
    FuelingEventStatus,
    GIDistress,
    Goal,
    IntegrationProvider,
    IntegrationStatus,
    Intensity,
    Level,
    NutritionPreference,
    ProductType,
    Sport,
)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    hashed_password: str
    created_at: datetime = Field(default_factory=utcnow)

    profile: "AthleteProfile" = Relationship(back_populates="user")


class AthleteProfile(SQLModel, table=True):
    __tablename__ = "athlete_profiles"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", unique=True)

    age: int | None = None
    sex: str | None = None  # optionnel
    weight_kg: float | None = None
    height_cm: float | None = None
    main_sport: Sport = Sport.running
    level: Level = Level.intermediate
    weekly_hours: float | None = None
    goal: Goal = Goal.performance
    digestive_tolerance: DigestiveTolerance = DigestiveTolerance.medium
    nutrition_preference: NutritionPreference = NutritionPreference.mixed
    preferred_brands: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    used_products: list[str] = Field(default_factory=list, sa_column=Column(JSON))

    user: User = Relationship(back_populates="profile")


class Product(SQLModel, table=True):
    __tablename__ = "products"

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    brand: str
    type: ProductType
    carbs_g: float  # glucides par unité (gel, bidon, barre…)
    caffeine_mg: float = 0
    sodium_mg: float = 0
    water_ml_recommended: float = 0  # eau conseillée avec la prise
    texture: str | None = None
    tags: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    created_by_user_id: int | None = Field(default=None, foreign_key="users.id")


class Activity(SQLModel, table=True):
    __tablename__ = "activities"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)

    sport: Sport
    planned_duration_min: int
    planned_distance_km: float | None = None
    elevation_gain_m: float | None = None
    intensity: Intensity = Intensity.moderate
    temperature_c: float | None = None
    humidity_pct: float | None = None
    start_time: datetime | None = None
    goal: ActivityGoal = ActivityGoal.training
    has_aid_stations: bool = False

    status: ActivityStatus = ActivityStatus.planned
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime = Field(default_factory=utcnow)

    # Provenance : manual (créée dans l'app), strava, gpx… + id externe pour dédupliquer.
    source: str = "manual"
    external_id: str | None = Field(default=None, index=True)

    plan: "FuelingPlan" = Relationship(back_populates="activity")


class FuelingPlan(SQLModel, table=True):
    __tablename__ = "fueling_plans"

    id: int | None = Field(default=None, primary_key=True)
    activity_id: int = Field(foreign_key="activities.id", unique=True)

    carbs_per_hour: float
    total_carbs: float
    hydration_note: str = ""
    sodium_note: str = ""
    explanation: str = ""
    warnings: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utcnow)

    activity: Activity = Relationship(back_populates="plan")
    events: list["FuelingEvent"] = Relationship(back_populates="plan")


class FuelingEvent(SQLModel, table=True):
    __tablename__ = "fueling_events"

    id: int | None = Field(default=None, primary_key=True)
    plan_id: int = Field(foreign_key="fueling_plans.id", index=True)
    product_id: int | None = Field(default=None, foreign_key="products.id")

    minute: int  # minute planifiée depuis le départ
    product_name: str
    carbs_g: float
    caffeine_mg: float = 0
    instruction: str = ""
    reason: str = ""

    status: FuelingEventStatus = FuelingEventStatus.planned
    actual_minute: int | None = None  # minute réelle de la prise (si confirmée)

    plan: FuelingPlan = Relationship(back_populates="events")


class IntakeLog(SQLModel, table=True):
    """Journal des prises réelles (planifiées confirmées ou manuelles)."""

    __tablename__ = "intake_logs"

    id: int | None = Field(default=None, primary_key=True)
    activity_id: int = Field(foreign_key="activities.id", index=True)
    fueling_event_id: int | None = Field(default=None, foreign_key="fueling_events.id")
    product_id: int | None = Field(default=None, foreign_key="products.id")

    minute: int
    carbs_g: float
    caffeine_mg: float = 0
    source: str = "planned"  # planned | manual
    created_at: datetime = Field(default_factory=utcnow)


class ActivityFeedback(SQLModel, table=True):
    __tablename__ = "activity_feedbacks"

    id: int | None = Field(default=None, primary_key=True)
    activity_id: int = Field(foreign_key="activities.id", unique=True)

    energy: int = Field(ge=1, le=5)
    hunger: int = Field(ge=1, le=5)
    gi_distress: GIDistress = GIDistress.none
    nausea: bool = False
    cramps: bool = False
    bonk: bool = False  # coup de mou
    well_tolerated_products: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    poorly_tolerated_products: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    comments: str | None = None
    created_at: datetime = Field(default_factory=utcnow)


class DigestiveProfile(SQLModel, table=True):
    """Profil digestif construit progressivement à partir des feedbacks."""

    __tablename__ = "digestive_profiles"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", unique=True)

    carb_tolerance_score: float = 50  # 0-100
    max_well_tolerated_carbs_per_hour: float | None = None
    recommended_next_carbs_per_hour: float | None = None
    tolerated_products: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    problematic_products: list[str] = Field(default_factory=list, sa_column=Column(JSON))
    advice: str = ""
    activities_analyzed: int = 0
    updated_at: datetime = Field(default_factory=utcnow)


class IntegrationAccount(SQLModel, table=True):
    __tablename__ = "integration_accounts"

    id: int | None = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    provider: IntegrationProvider
    status: IntegrationStatus = IntegrationStatus.disconnected
    external_user_id: str | None = None
    connected_at: datetime | None = None

    # Tokens OAuth. MVP : stockés en clair — à chiffrer (KMS/Fernet) avant prod.
    access_token: str | None = None
    refresh_token: str | None = None
    token_expires_at: datetime | None = None
