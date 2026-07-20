"""Implémentations mock des providers — MVP uniquement.

Chaque mock retourne des données factices plausibles, pour développer
l'UI et les flux sans dépendre des accès partenaires.
"""

from datetime import datetime, timedelta, timezone

from app.integrations.base import ActivitySummary, IntegrationProviderBase, ProviderInfo


class _BaseMockProvider(IntegrationProviderBase):
    def get_authorization_url(self, user_id: int) -> str:
        return f"https://example.com/oauth/{self.info.provider}?user={user_id}"

    def import_activities(self, user_id: int, since: datetime | None = None) -> list[ActivitySummary]:
        now = datetime.now(timezone.utc)
        return [
            ActivitySummary(
                external_id=f"{self.info.provider}-mock-1",
                sport="running",
                start_time=now - timedelta(days=2),
                duration_min=95,
                distance_km=18.2,
                elevation_gain_m=240,
                avg_heart_rate=152,
                avg_pace_min_per_km=5.13,
            ),
            ActivitySummary(
                external_id=f"{self.info.provider}-mock-2",
                sport="cycling",
                start_time=now - timedelta(days=5),
                duration_min=180,
                distance_km=82.0,
                elevation_gain_m=950,
                avg_heart_rate=138,
                avg_power_w=205,
            ),
        ]

    def sync_completed_activity(self, user_id: int, external_id: str) -> ActivitySummary | None:
        activities = self.import_activities(user_id)
        return activities[0] if activities else None

    def export_fueling_plan(self, user_id: int, plan_payload: dict) -> bool:
        return False  # pas d'export réel dans le MVP

    def supports_watch_notifications(self) -> bool:
        return False


class GarminProvider(_BaseMockProvider):
    info = ProviderInfo(
        provider="garmin",
        display_name="Garmin Connect",
        available_in_mvp=False,
        note=(
            "Prévu : Garmin Activity API + Health API (programme partenaire requis), "
            "notifications montre via Connect IQ."
        ),
    )


class CorosProvider(_BaseMockProvider):
    info = ProviderInfo(
        provider="coros",
        display_name="COROS",
        available_in_mvp=False,
        note="Accès API partenaire non garanti — architecture prête, intégration non promise.",
    )


class SuuntoProvider(_BaseMockProvider):
    info = ProviderInfo(
        provider="suunto",
        display_name="Suunto",
        available_in_mvp=False,
        note="Prévu : Suunto Partner API + SuuntoPlus Guides (approbation requise).",
    )


class StravaProvider(_BaseMockProvider):
    info = ProviderInfo(
        provider="strava",
        display_name="Strava",
        available_in_mvp=True,
        note=(
            "Import d'activités via l'API OAuth2 officielle. Connecte ton compte "
            "puis lance l'import depuis les réglages."
        ),
    )


class AppleHealthProvider(_BaseMockProvider):
    info = ProviderInfo(
        provider="apple_health",
        display_name="Apple Health",
        available_in_mvp=False,
        note="Accès local via HealthKit côté mobile (pas d'API serveur).",
    )
