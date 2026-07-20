"""Intégration Strava réelle — OAuth2 + import d'activités (MVP 2).

API officielle uniquement (https://developers.strava.com). Prérequis :
créer une app sur https://www.strava.com/settings/api et renseigner
STRAVA_CLIENT_ID / STRAVA_CLIENT_SECRET dans backend/.env.

Note d'architecture : contrairement aux mocks, ce module a besoin de la DB
(tokens par utilisateur). Les routes l'appellent directement ; l'interface
IntegrationProviderBase reste la cible quand plusieurs providers réels
coexisteront (MVP 3).
"""

from datetime import datetime, timedelta, timezone

import httpx
from sqlmodel import Session, select

from app.core.config import get_settings
from app.models.entities import Activity, IntegrationAccount
from app.models.enums import (
    ActivityGoal,
    ActivityStatus,
    IntegrationProvider,
    IntegrationStatus,
    Intensity,
    Sport,
)

STRAVA_AUTH_URL = "https://www.strava.com/oauth/authorize"
STRAVA_TOKEN_URL = "https://www.strava.com/oauth/token"
STRAVA_API = "https://www.strava.com/api/v3"

# Mapping sport_type Strava -> sports FuelPilot. Les sports non couverts
# (natation seule, ski…) sont ignorés à l'import.
SPORT_MAPPING: dict[str, Sport] = {
    "Run": Sport.running,
    "TrailRun": Sport.trail,
    "Ride": Sport.cycling,
    "VirtualRide": Sport.cycling,
    "GravelRide": Sport.gravel,
    "MountainBikeRide": Sport.gravel,
    "VirtualRun": Sport.running,
}


class StravaNotConfigured(Exception):
    """Identifiants Strava absents du .env."""


def _require_config() -> tuple[str, str]:
    settings = get_settings()
    if not settings.strava_client_id or not settings.strava_client_secret:
        raise StravaNotConfigured(
            "STRAVA_CLIENT_ID / STRAVA_CLIENT_SECRET manquants dans backend/.env. "
            "Crée une app sur https://www.strava.com/settings/api"
        )
    return settings.strava_client_id, settings.strava_client_secret


def build_authorize_url(state: str) -> str:
    client_id, _ = _require_config()
    settings = get_settings()
    params = httpx.QueryParams(
        client_id=client_id,
        redirect_uri=settings.strava_redirect_uri,
        response_type="code",
        approval_prompt="auto",
        scope="activity:read_all",
        state=state,
    )
    return f"{STRAVA_AUTH_URL}?{params}"


def exchange_code(session: Session, user_id: int, code: str) -> IntegrationAccount:
    """Échange le code OAuth contre des tokens et les persiste."""
    client_id, client_secret = _require_config()
    response = httpx.post(
        STRAVA_TOKEN_URL,
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "code": code,
            "grant_type": "authorization_code",
        },
        timeout=20,
    )
    response.raise_for_status()
    data = response.json()

    account = session.exec(
        select(IntegrationAccount).where(
            IntegrationAccount.user_id == user_id,
            IntegrationAccount.provider == IntegrationProvider.strava,
        )
    ).first() or IntegrationAccount(user_id=user_id, provider=IntegrationProvider.strava)

    account.status = IntegrationStatus.connected
    account.external_user_id = str(data.get("athlete", {}).get("id", ""))
    account.access_token = data["access_token"]
    account.refresh_token = data["refresh_token"]
    account.token_expires_at = datetime.fromtimestamp(data["expires_at"], tz=timezone.utc)
    account.connected_at = datetime.now(timezone.utc)
    session.add(account)
    session.commit()
    session.refresh(account)
    return account


def _get_valid_token(session: Session, account: IntegrationAccount) -> str:
    """Retourne un access token valide, en le rafraîchissant si expiré."""
    expires = account.token_expires_at
    if expires and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires and expires > datetime.now(timezone.utc) + timedelta(minutes=5):
        return account.access_token or ""

    client_id, client_secret = _require_config()
    response = httpx.post(
        STRAVA_TOKEN_URL,
        data={
            "client_id": client_id,
            "client_secret": client_secret,
            "grant_type": "refresh_token",
            "refresh_token": account.refresh_token,
        },
        timeout=20,
    )
    response.raise_for_status()
    data = response.json()
    account.access_token = data["access_token"]
    account.refresh_token = data["refresh_token"]
    account.token_expires_at = datetime.fromtimestamp(data["expires_at"], tz=timezone.utc)
    session.add(account)
    session.commit()
    return account.access_token or ""


def map_strava_activity(user_id: int, raw: dict) -> Activity | None:
    """Convertit une activité Strava en Activity FuelPilot (None si sport non couvert)."""
    sport = SPORT_MAPPING.get(raw.get("sport_type", ""))
    if sport is None:
        return None
    duration_s = raw.get("moving_time") or raw.get("elapsed_time") or 0
    if duration_s < 15 * 60:  # ignorer les mini-activités
        return None

    start = datetime.fromisoformat(raw["start_date"].replace("Z", "+00:00"))
    return Activity(
        user_id=user_id,
        sport=sport,
        planned_duration_min=round(duration_s / 60),
        planned_distance_km=round((raw.get("distance") or 0) / 1000, 2) or None,
        elevation_gain_m=raw.get("total_elevation_gain"),
        intensity=Intensity.moderate,
        start_time=start,
        goal=ActivityGoal.training,
        status=ActivityStatus.completed,
        started_at=start,
        completed_at=start + timedelta(seconds=duration_s),
        source="strava",
        external_id=f"strava-{raw['id']}",
    )


def import_activities(session: Session, user_id: int, per_page: int = 30) -> int:
    """Importe les dernières activités Strava. Retourne le nombre créé (dédupliqué)."""
    account = session.exec(
        select(IntegrationAccount).where(
            IntegrationAccount.user_id == user_id,
            IntegrationAccount.provider == IntegrationProvider.strava,
            IntegrationAccount.status == IntegrationStatus.connected,
        )
    ).first()
    if account is None:
        raise StravaNotConfigured("Compte Strava non connecté")

    token = _get_valid_token(session, account)
    response = httpx.get(
        f"{STRAVA_API}/athlete/activities",
        params={"per_page": per_page},
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    )
    response.raise_for_status()

    existing_ids = {
        a.external_id
        for a in session.exec(
            select(Activity).where(Activity.user_id == user_id, Activity.source == "strava")
        )
    }

    created = 0
    for raw in response.json():
        activity = map_strava_activity(user_id, raw)
        if activity is None or activity.external_id in existing_ids:
            continue
        session.add(activity)
        created += 1
    session.commit()
    return created
