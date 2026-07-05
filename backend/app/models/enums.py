"""Enums partagés par les modèles et les schémas API."""

from enum import Enum


class Sport(str, Enum):
    running = "running"
    trail = "trail"
    cycling = "cycling"
    gravel = "gravel"
    triathlon = "triathlon"


class Level(str, Enum):
    beginner = "beginner"
    intermediate = "intermediate"
    advanced = "advanced"
    elite = "elite"


class Goal(str, Enum):
    performance = "performance"
    ultra = "ultra"
    marathon = "marathon"
    trail = "trail"
    cycling = "cycling"
    maintenance = "maintenance"


class DigestiveTolerance(str, Enum):
    low = "low"
    medium = "medium"
    good = "good"
    very_good = "very_good"


class NutritionPreference(str, Enum):
    gels = "gels"
    drink = "drink"
    bars = "bars"
    mixed = "mixed"


class ProductType(str, Enum):
    gel = "gel"
    drink = "drink"
    bar = "bar"
    puree = "puree"  # compote
    real_food = "real_food"  # ravito : banane, etc.


class Intensity(str, Enum):
    easy = "easy"
    moderate = "moderate"
    race = "race"
    competition = "competition"


class ActivityGoal(str, Enum):
    training = "training"
    long_run = "long_run"
    race = "race"
    nutrition_test = "nutrition_test"


class ActivityStatus(str, Enum):
    planned = "planned"
    in_progress = "in_progress"
    completed = "completed"


class FuelingEventStatus(str, Enum):
    planned = "planned"
    taken = "taken"
    delayed = "delayed"
    skipped = "skipped"


class GIDistress(str, Enum):
    none = "none"
    light = "light"
    moderate = "moderate"
    severe = "severe"


class IntegrationProvider(str, Enum):
    garmin = "garmin"
    coros = "coros"
    suunto = "suunto"
    strava = "strava"
    apple_health = "apple_health"


class IntegrationStatus(str, Enum):
    disconnected = "disconnected"
    pending = "pending"
    connected = "connected"
