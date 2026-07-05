"""Données mockées : bibliothèque de produits nutritionnels de départ."""

from sqlmodel import Session, select

from app.models.entities import Product
from app.models.enums import ProductType

SEED_PRODUCTS: list[dict] = [
    dict(
        name="Gel 100", brand="Maurten", type=ProductType.gel, carbs_g=25,
        caffeine_mg=0, sodium_mg=22, water_ml_recommended=100, texture="hydrogel",
        tags=["vegan", "sans_gluten", "hydrogel"],
    ),
    dict(
        name="Gel 100 CAF 100", brand="Maurten", type=ProductType.gel, carbs_g=25,
        caffeine_mg=100, sodium_mg=22, water_ml_recommended=100, texture="hydrogel",
        tags=["vegan", "sans_gluten", "cafeine", "hydrogel"],
    ),
    dict(
        name="Gel 160", brand="Maurten", type=ProductType.gel, carbs_g=40,
        caffeine_mg=0, sodium_mg=30, water_ml_recommended=150, texture="hydrogel",
        tags=["vegan", "sans_gluten", "hydrogel"],
    ),
    dict(
        name="Beta Fuel Gel", brand="SIS", type=ProductType.gel, carbs_g=40,
        caffeine_mg=0, sodium_mg=20, water_ml_recommended=150, texture="liquide",
        tags=["vegan", "ratio_1:0.8"],
    ),
    dict(
        name="C30 Energy Gel", brand="Neversecond", type=ProductType.gel, carbs_g=30,
        caffeine_mg=0, sodium_mg=200, water_ml_recommended=120, texture="liquide",
        tags=["vegan", "sans_gluten"],
    ),
    dict(
        name="PF 30 Gel", brand="Precision Fuel", type=ProductType.gel, carbs_g=30,
        caffeine_mg=0, sodium_mg=0, water_ml_recommended=120, texture="gel",
        tags=["vegan", "sans_gluten"],
    ),
    dict(
        name="Boisson glucidique (bidon 500 ml)", brand="Générique", type=ProductType.drink,
        carbs_g=60, caffeine_mg=0, sodium_mg=400, water_ml_recommended=0,
        texture="liquide", tags=["isotonic"],
    ),
    dict(
        name="Banane", brand="Ravito", type=ProductType.real_food, carbs_g=25,
        caffeine_mg=0, sodium_mg=1, water_ml_recommended=100, texture="solide",
        tags=["vegan", "sans_gluten", "naturel"],
    ),
    dict(
        name="Barre énergétique", brand="Générique", type=ProductType.bar, carbs_g=35,
        caffeine_mg=0, sodium_mg=80, water_ml_recommended=150, texture="solide",
        tags=["solide"],
    ),
    dict(
        name="Compote énergétique", brand="Générique", type=ProductType.puree, carbs_g=22,
        caffeine_mg=0, sodium_mg=15, water_ml_recommended=50, texture="compote",
        tags=["vegan", "sans_gluten", "digeste"],
    ),
]


def seed_products(session: Session) -> int:
    """Insère les produits de départ si la table est vide. Retourne le nombre inséré."""
    existing = session.exec(select(Product).limit(1)).first()
    if existing:
        return 0
    for data in SEED_PRODUCTS:
        session.add(Product(**data))
    session.commit()
    return len(SEED_PRODUCTS)
