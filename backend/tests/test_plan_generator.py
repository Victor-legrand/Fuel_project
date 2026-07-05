"""Tests du générateur de plan (affectation des produits aux créneaux)."""

from app.db.seed import SEED_PRODUCTS
from app.models.enums import NutritionPreference, ProductType, Sport
from app.services.plan_generator import generate_plan
from app.services.nutrition_engine import FuelingSlot


def make_slots(duration=180, interval=25, size=27):
    slots, minute = [], 25
    while minute <= duration - 15:
        slots.append(FuelingSlot(minute=minute, target_carbs_g=size, reason="test"))
        minute += interval
    return slots


def products_with_ids():
    # Instancie les produits du seed avec des ids simulés (hors DB).
    from app.models.entities import Product

    return [Product(**data, id=i) for i, data in enumerate(SEED_PRODUCTS, start=1)]


def gen(preference=NutritionPreference.mixed, duration=180, **kwargs):
    return generate_plan(
        slots=make_slots(duration=duration),
        products=products_with_ids(),
        preference=preference,
        sport=Sport.running,
        duration_min=duration,
        **kwargs,
    )


def test_plan_hits_target_within_15_percent():
    duration = 180
    plan = gen(duration=duration)
    target_total = 27 * len(make_slots(duration=duration))
    assert abs(plan.total_carbs - target_total) / target_total <= 0.15


def test_no_caffeine_before_60_minutes():
    plan = gen(preference=NutritionPreference.gels)
    for e in plan.events:
        if e.caffeine_mg > 0:
            assert e.minute >= 60


def test_caffeine_total_capped():
    plan = gen(preference=NutritionPreference.gels, duration=360, weight_kg=70)
    assert sum(e.caffeine_mg for e in plan.events) <= 70 * 3 + 100  # cap + un produit max


def test_mixed_preference_avoids_gel_streaks():
    plan = gen(preference=NutritionPreference.mixed, duration=300)
    streak = max_streak = 0
    for e in plan.events:
        streak = streak + 1 if e.product.type == ProductType.gel else 0
        max_streak = max(max_streak, streak)
    assert max_streak <= 2


def test_gel_preference_prioritizes_gels():
    plan = gen(preference=NutritionPreference.gels)
    gel_events = [e for e in plan.events if e.product.type == ProductType.gel]
    assert len(gel_events) >= len(plan.events) * 0.7


def test_no_massive_single_intake():
    plan = gen(duration=300)
    assert all(e.carbs_g <= 45 for e in plan.events)


def test_summary_counts_products_to_carry():
    plan = gen()
    assert sum(plan.products_to_carry.values()) == len(plan.events)
    assert plan.avg_carbs_per_hour > 0


def test_preferred_brand_is_favored():
    plan = gen(preference=NutritionPreference.gels, preferred_brands=["Maurten"])
    brands = [e.product.brand for e in plan.events if e.product.type == ProductType.gel]
    assert brands and all(b == "Maurten" for b in brands[:2])
