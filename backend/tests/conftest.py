import os

# Base SQLite en mémoire + settings de test AVANT tout import de l'app.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-secret-key-long-enough-for-hs256-0000"
os.environ["SEED_PRODUCTS"] = "true"

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.db import session as db_session
from app.db.seed import seed_products
from app.main import app


@pytest.fixture
def client():
    # Engine mémoire partagé entre les connexions du test.
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    db_session._engine = engine
    SQLModel.metadata.create_all(engine)
    with Session(engine) as s:
        seed_products(s)

    def override_get_session():
        with Session(engine) as s:
            yield s

    app.dependency_overrides[db_session.get_session] = override_get_session
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    db_session._engine = None


@pytest.fixture
def auth_client(client):
    """Client avec un utilisateur inscrit et un token en header."""
    r = client.post("/auth/register", json={"email": "athlete@test.com", "password": "password123"})
    assert r.status_code == 201, r.text
    token = r.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client
