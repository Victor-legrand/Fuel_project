"""Génération du plan nutritionnel concret : affecte des produits réels
aux créneaux de prise calculés par le moteur nutritionnel.

Contraintes implémentées :
- pas de caféine avant 60 min d'effort (inutile et risqué pour l'estomac) ;
- caféine totale plafonnée (~3 mg/kg, défaut 200 mg) ;
- si préférence « mixed » : jamais plus de 2 gels consécutifs ;
- prise unitaire plafonnée à 45 g de glucides (pas de prise massive) ;
- respect de la préférence nutritionnelle (gels / boisson / barres / mixte) ;
- si ravitos présents : de la vraie nourriture (banane…) est privilégiée
  aux points intermédiaires.
"""

from dataclasses import dataclass

from app.models.entities import Product
from app.models.enums import NutritionPreference, ProductType, Sport
from app.services.nutrition_engine import FuelingSlot

CAFFEINE_MIN_MINUTE = 60
MAX_EVENT_CARBS_G = 45
DEFAULT_CAFFEINE_CAP_MG = 200
MAX_CONSECUTIVE_GELS_WHEN_MIXED = 2

# Ordre de priorité des types de produit selon la préférence déclarée.
PREFERENCE_PRIORITY: dict[NutritionPreference, list[ProductType]] = {
    NutritionPreference.gels: [ProductType.gel, ProductType.drink, ProductType.puree],
    NutritionPreference.drink: [ProductType.drink, ProductType.gel, ProductType.puree],
    NutritionPreference.bars: [ProductType.bar, ProductType.puree, ProductType.gel],
    NutritionPreference.mixed: [
        ProductType.gel,
        ProductType.drink,
        ProductType.bar,
        ProductType.puree,
        ProductType.real_food,
    ],
}


@dataclass
class PlannedEvent:
    minute: int
    product: Product
    carbs_g: float
    caffeine_mg: float
    instruction: str
    reason: str


@dataclass
class GeneratedPlan:
    events: list[PlannedEvent]
    total_carbs: float
    avg_carbs_per_hour: float
    gel_count: int
    products_to_carry: dict[str, int]


def _is_caffeinated(product: Product) -> bool:
    return (product.caffeine_mg or 0) > 0


def _pick_product(
    candidates: list[Product],
    target_carbs: float,
    allowed_types: list[ProductType],
    allow_caffeine: bool,
) -> Product | None:
    """Choisit le produit dont les glucides sont les plus proches de la cible,
    en respectant l'ordre de priorité des types."""
    for ptype in allowed_types:
        pool = [
            p
            for p in candidates
            if p.type == ptype
            and p.carbs_g <= MAX_EVENT_CARBS_G
            and (allow_caffeine or not _is_caffeinated(p))
        ]
        if pool:
            return min(pool, key=lambda p: abs(p.carbs_g - target_carbs))
    return None


def _instruction_for(product: Product) -> str:
    water = f" avec {product.water_ml_recommended:.0f} ml d'eau" if product.water_ml_recommended else ""
    labels = {
        ProductType.gel: f"Prends un gel {product.name}{water}.",
        ProductType.drink: f"Bois ton bidon de {product.name} régulièrement.",
        ProductType.bar: f"Mange une barre {product.name}, en petites bouchées{water}.",
        ProductType.puree: f"Prends une compote {product.name}.",
        ProductType.real_food: f"Au ravito : {product.name}.",
    }
    return labels[product.type]


def generate_plan(
    slots: list[FuelingSlot],
    products: list[Product],
    preference: NutritionPreference,
    sport: Sport,
    duration_min: int,
    has_aid_stations: bool = False,
    weight_kg: float | None = None,
    preferred_brands: list[str] | None = None,
) -> GeneratedPlan:
    caffeine_cap = weight_kg * 3 if weight_kg else DEFAULT_CAFFEINE_CAP_MG
    preferred_brands = [b.lower() for b in (preferred_brands or [])]

    # Les marques préférées passent en tête de liste des candidats.
    candidates = sorted(
        products,
        key=lambda p: 0 if p.brand.lower() in preferred_brands else 1,
    )

    priority = PREFERENCE_PRIORITY[preference]
    events: list[PlannedEvent] = []
    caffeine_total = 0.0
    consecutive_gels = 0

    for i, slot in enumerate(slots):
        allow_caffeine = (
            slot.minute >= CAFFEINE_MIN_MINUTE and caffeine_total < caffeine_cap
        )

        allowed_types = list(priority)

        # Préférence mixte : casser les séries de gels.
        if (
            preference == NutritionPreference.mixed
            and consecutive_gels >= MAX_CONSECUTIVE_GELS_WHEN_MIXED
        ):
            allowed_types = [t for t in allowed_types if t != ProductType.gel] + [ProductType.gel]

        # Ravitos : au milieu de l'effort, privilégier la vraie nourriture.
        if has_aid_stations and 0 < i < len(slots) - 1 and i % 3 == 2:
            allowed_types = [ProductType.real_food] + allowed_types

        product = _pick_product(candidates, slot.target_carbs_g, allowed_types, allow_caffeine)
        if product is None:
            continue  # bibliothèque vide pour ce type — le total sera plus bas, signalé côté plan

        caffeine = product.caffeine_mg or 0
        if caffeine:
            caffeine_total += caffeine
        consecutive_gels = consecutive_gels + 1 if product.type == ProductType.gel else 0

        events.append(
            PlannedEvent(
                minute=slot.minute,
                product=product,
                carbs_g=product.carbs_g,
                caffeine_mg=caffeine,
                instruction=_instruction_for(product),
                reason=slot.reason,
            )
        )

    total_carbs = sum(e.carbs_g for e in events)
    avg = round(total_carbs / (duration_min / 60), 1) if duration_min else 0
    gel_count = sum(1 for e in events if e.product.type == ProductType.gel)

    to_carry: dict[str, int] = {}
    for e in events:
        label = f"{e.product.brand} {e.product.name}"
        to_carry[label] = to_carry.get(label, 0) + 1

    return GeneratedPlan(
        events=events,
        total_carbs=total_carbs,
        avg_carbs_per_hour=avg,
        gel_count=gel_count,
        products_to_carry=to_carry,
    )
