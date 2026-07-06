"""Test d'intégration : parcours complet d'un athlète dans l'API."""


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_register_login_me(client):
    r = client.post("/auth/register", json={"email": "a@b.com", "password": "password123"})
    assert r.status_code == 201
    r = client.post("/auth/login", json={"email": "a@b.com", "password": "password123"})
    assert r.status_code == 200
    token = r.json()["access_token"]
    r = client.get("/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "a@b.com"
    assert r.json()["profile"] is not None


def test_duplicate_register_rejected(client):
    client.post("/auth/register", json={"email": "a@b.com", "password": "password123"})
    r = client.post("/auth/register", json={"email": "a@b.com", "password": "password123"})
    assert r.status_code == 409


def test_products_seeded(auth_client):
    r = auth_client.get("/products")
    assert r.status_code == 200
    names = [p["name"] for p in r.json()]
    assert "Gel 100" in names
    assert "Banane" in names


def test_full_activity_flow(auth_client):
    # 1. Compléter le profil.
    r = auth_client.put("/me/profile", json={
        "weight_kg": 68, "level": "advanced", "digestive_tolerance": "good",
        "nutrition_preference": "mixed", "main_sport": "trail",
    })
    assert r.status_code == 200

    # 2. Créer une activité longue.
    r = auth_client.post("/activities", json={
        "sport": "trail", "planned_duration_min": 180, "planned_distance_km": 25,
        "elevation_gain_m": 1400, "intensity": "race", "temperature_c": 18,
        "goal": "race", "has_aid_stations": True,
    })
    assert r.status_code == 201
    activity_id = r.json()["id"]

    # 3. Générer le plan.
    r = auth_client.post(f"/activities/{activity_id}/generate-plan")
    assert r.status_code == 200
    plan = r.json()
    assert plan["carbs_per_hour"] >= 60
    assert len(plan["events"]) >= 3
    assert plan["summary"]["total_carbs"] > 0
    assert any("montée" in w.lower() for w in plan["warnings"])

    # 4. Démarrer, confirmer une prise, reporter une autre, ignorer une autre.
    r = auth_client.post(f"/activities/{activity_id}/start")
    assert r.status_code == 200
    events = plan["events"]
    r = auth_client.post(
        f"/activities/{activity_id}/fueling-events/{events[0]['id']}/confirm",
        json={"minute": 26},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "taken"
    r = auth_client.post(
        f"/activities/{activity_id}/fueling-events/{events[1]['id']}/delay",
        json={"minutes": 5},
    )
    assert r.status_code == 200
    assert r.json()["minute"] == events[1]["minute"] + 5
    r = auth_client.post(f"/activities/{activity_id}/fueling-events/{events[2]['id']}/skip")
    assert r.json()["status"] == "skipped"

    # 5. Prise manuelle (banane au ravito).
    r = auth_client.post(f"/activities/{activity_id}/intake", json={"minute": 95, "carbs_g": 25})
    assert r.status_code == 201

    # 6. Feedback post-activité.
    r = auth_client.post(f"/activities/{activity_id}/feedback", json={
        "energy": 4, "hunger": 2, "gi_distress": "none", "nausea": False,
        "cramps": False, "bonk": False,
        "well_tolerated_products": ["Maurten Gel 100"],
        "poorly_tolerated_products": [],
        "comments": "Très bonne sortie",
    })
    assert r.status_code == 201

    # 7. Le profil digestif est alimenté.
    r = auth_client.get("/digestive-profile")
    assert r.status_code == 200
    dp = r.json()
    assert dp["activities_analyzed"] == 1
    assert "Maurten Gel 100" in dp["tolerated_products"]


def test_plan_uses_digestive_profile_after_feedback(auth_client):
    """La boucle d'apprentissage : feedback -> profil digestif -> plan suivant personnalisé."""
    auth_client.put("/me/profile", json={
        "weight_kg": 68, "level": "advanced", "digestive_tolerance": "good",
    })

    # Première sortie : peu de glucides pris (35 g/h) mais bien tolérés.
    r = auth_client.post("/activities", json={
        "sport": "running", "planned_duration_min": 120, "intensity": "moderate",
    })
    activity_id = r.json()["id"]
    auth_client.post(f"/activities/{activity_id}/generate-plan")
    auth_client.post(f"/activities/{activity_id}/start")
    auth_client.post(f"/activities/{activity_id}/intake", json={"minute": 30, "carbs_g": 35})
    auth_client.post(f"/activities/{activity_id}/intake", json={"minute": 60, "carbs_g": 35})
    auth_client.post(f"/activities/{activity_id}/feedback", json={
        "energy": 4, "hunger": 2, "gi_distress": "none",
    })

    dp = auth_client.get("/digestive-profile").json()
    assert dp["recommended_next_carbs_per_hour"] == 40  # 35 bien tolérés + 5

    # Sortie suivante : la cible du plan reflète le profil digestif (40 g/h),
    # pas la valeur générique (70 g/h pour 3 h modérée avec bonne tolérance).
    r = auth_client.post("/activities", json={
        "sport": "running", "planned_duration_min": 180, "intensity": "moderate",
    })
    plan = auth_client.post(f"/activities/{r.json()['id']}/generate-plan").json()
    assert plan["carbs_per_hour"] == 40
    assert "profil digestif" in plan["explanation"]


def test_custom_product_appears_in_library(auth_client):
    r = auth_client.post("/products", json={
        "name": "Mon gel maison", "brand": "DIY", "type": "gel",
        "carbs_g": 28, "sodium_mg": 120, "tags": ["fait_maison"],
    })
    assert r.status_code == 201
    created = r.json()
    assert created["created_by_user_id"] is not None

    products = auth_client.get("/products").json()
    mine = [p for p in products if p["name"] == "Mon gel maison"]
    assert len(mine) == 1
    assert mine[0]["carbs_g"] == 28


def test_cannot_access_other_users_activity(auth_client, client):
    r = auth_client.post("/activities", json={"sport": "running", "planned_duration_min": 90})
    activity_id = r.json()["id"]

    r2 = client.post("/auth/register", json={"email": "other@test.com", "password": "password123"})
    other_token = r2.json()["access_token"]
    r = client.get(
        f"/activities/{activity_id}",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert r.status_code == 404


def test_integrations_status(auth_client):
    r = auth_client.get("/integrations/status")
    assert r.status_code == 200
    providers = {p["provider"] for p in r.json()}
    assert providers == {"garmin", "coros", "suunto", "strava", "apple_health"}
    assert all(p["status"] == "disconnected" for p in r.json())
