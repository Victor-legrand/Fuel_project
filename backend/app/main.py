"""Point d'entrée FastAPI — FuelPilot API."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session

from app.api.routes import activities, auth, digestive, imports, integrations, products, users
from app.core.config import get_settings
from app.db.seed import seed_products
from app.db.session import get_engine, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if get_settings().seed_products:
        with Session(get_engine()) as session:
            seed_products(session)
    yield


app = FastAPI(
    title="FuelPilot API",
    description="Copilote nutritionnel pour les sports d'endurance.",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS ouvert pour le développement (Expo web / simulateurs).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(products.router)
app.include_router(activities.router)
app.include_router(digestive.router)
app.include_router(imports.router)
app.include_router(integrations.router)


@app.get("/health", tags=["health"])
def health() -> dict:
    return {"status": "ok"}
