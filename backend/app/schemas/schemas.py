"""Schémas Pydantic (entrées/sorties API)."""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.models.enums import (
    ActivityGoal,
    ActivityStatus,
    DigestiveTolerance,
    FuelingEventStatus,
    GIDistress,
    Goal,
    Intensity,
    Level,
    NutritionPreference,
    ProductType,
    Sport,
)

# ---------------------------------------------------------------- Auth / User


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ProfileUpdate(BaseModel):
    age: int | None = None
    sex: str | None = None
    weight_kg: float | None = None
    height_cm: float | None = None
    main_sport: Sport | None = None
    level: Level | None = None
    weekly_hours: float | None = None
    goal: Goal | None = None
    digestive_tolerance: DigestiveTolerance | None = None
    nutrition_preference: NutritionPreference | None = None
    preferred_brands: list[str] | None = None
    used_products: list[str] | None = None


class ProfileOut(BaseModel):
    age: int | None
    sex: str | None
    weight_kg: float | None
    height_cm: float | None
    main_sport: Sport
    level: Level
    weekly_hours: float | None
    goal: Goal
    digestive_tolerance: DigestiveTolerance
    nutrition_preference: NutritionPreference
    preferred_brands: list[str]
    used_products: list[str]


class MeOut(BaseModel):
    id: int
    email: str
    profile: ProfileOut | None


# ------------------------------------------------------------------- Products


class ProductCreate(BaseModel):
    name: str
    brand: str
    type: ProductType
    carbs_g: float = Field(gt=0)
    caffeine_mg: float = 0
    sodium_mg: float = 0
    water_ml_recommended: float = 0
    texture: str | None = None
    tags: list[str] = []


class ProductOut(ProductCreate):
    id: int
    created_by_user_id: int | None = None  # non nul = produit perso


# ----------------------------------------------------------------- Activities


class ActivityCreate(BaseModel):
    sport: Sport
    planned_duration_min: int = Field(gt=0, le=24 * 60)
    planned_distance_km: float | None = None
    elevation_gain_m: float | None = None
    intensity: Intensity = Intensity.moderate
    temperature_c: float | None = None
    humidity_pct: float | None = None
    start_time: datetime | None = None
    goal: ActivityGoal = ActivityGoal.training
    has_aid_stations: bool = False


class FuelingEventOut(BaseModel):
    id: int
    minute: int
    product_id: int | None
    product_name: str
    carbs_g: float
    caffeine_mg: float
    instruction: str
    reason: str
    status: FuelingEventStatus
    actual_minute: int | None


class PlanSummary(BaseModel):
    total_carbs: float
    avg_carbs_per_hour: float
    gel_count: int
    products_to_carry: dict[str, int]  # nom produit -> quantité


class FuelingPlanOut(BaseModel):
    id: int
    carbs_per_hour: float
    total_carbs: float
    hydration_note: str
    sodium_note: str
    explanation: str
    warnings: list[str]
    events: list[FuelingEventOut]
    summary: PlanSummary


class ActivityOut(BaseModel):
    id: int
    sport: Sport
    planned_duration_min: int
    planned_distance_km: float | None
    elevation_gain_m: float | None
    intensity: Intensity
    temperature_c: float | None
    humidity_pct: float | None
    start_time: datetime | None
    goal: ActivityGoal
    has_aid_stations: bool
    status: ActivityStatus
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    source: str = "manual"
    external_id: str | None = None


class ActivitySummaryOut(BaseModel):
    planned_carbs_per_hour: float | None
    planned_total_carbs: float | None
    planned_events: int
    actual_total_carbs: float
    actual_carbs_per_hour: float | None
    duration_min: int
    events_taken: int
    events_skipped: int
    events_delayed: int
    manual_intakes: int
    adherence_pct: float | None
    verdict: str


class StravaImportResult(BaseModel):
    imported: int
    message: str


class GPXImportResult(BaseModel):
    activity_id: int
    duration_min: int
    distance_km: float | None
    elevation_gain_m: float | None
    message: str


class DelayRequest(BaseModel):
    minutes: int = Field(default=5, gt=0, le=60)


class ConfirmRequest(BaseModel):
    minute: int | None = None  # minute réelle de la prise, sinon minute planifiée


class ManualIntakeRequest(BaseModel):
    minute: int = Field(ge=0)
    carbs_g: float = Field(gt=0)
    caffeine_mg: float = 0
    product_id: int | None = None


class FeedbackCreate(BaseModel):
    energy: int = Field(ge=1, le=5)
    hunger: int = Field(ge=1, le=5)
    gi_distress: GIDistress = GIDistress.none
    nausea: bool = False
    cramps: bool = False
    bonk: bool = False
    well_tolerated_products: list[str] = []
    poorly_tolerated_products: list[str] = []
    comments: str | None = None


class DigestiveProfileOut(BaseModel):
    carb_tolerance_score: float
    max_well_tolerated_carbs_per_hour: float | None
    recommended_next_carbs_per_hour: float | None
    tolerated_products: list[str]
    problematic_products: list[str]
    advice: str
    activities_analyzed: int
    updated_at: datetime


class IntegrationStatusOut(BaseModel):
    provider: str
    status: str
    display_name: str
    available_in_mvp: bool
    note: str
