"""Couche d'abstraction pour les intégrations montres / plateformes.

Le MVP n'implémente que des mocks, mais tout le reste de l'application ne
doit dépendre QUE de cette interface. Les vraies intégrations (OAuth,
webhooks, API partenaires) viendront s'y brancher sans changer les appels.

Points d'attention par plateforme (voir docs/future_integrations.md) :
- Garmin  : Activity API + Health API (programme partenaire, approbation
  requise) ; notifications montre via Connect IQ.
- Suunto  : Suunto Partner API + SuuntoPlus Guides (approbation requise).
- Coros   : API partenaire à l'accès non garanti — architecture compatible
  mais aucune promesse produit tant que l'accès n'est pas obtenu.
- Strava  : API publique OAuth2 (quota de requêtes), import d'activités.
- Apple Health : accès local sur l'appareil via HealthKit (pas d'API serveur).

Aucun scraping non officiel, jamais.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class ProviderInfo:
    provider: str
    display_name: str
    available_in_mvp: bool
    note: str


@dataclass
class ActivitySummary:
    """Activité importée depuis une plateforme externe."""

    external_id: str
    sport: str
    start_time: datetime
    duration_min: float
    distance_km: float | None = None
    elevation_gain_m: float | None = None
    avg_heart_rate: float | None = None
    avg_power_w: float | None = None
    avg_pace_min_per_km: float | None = None
    raw: dict = field(default_factory=dict)


class IntegrationProviderBase(ABC):
    """Interface commune à toutes les plateformes."""

    info: ProviderInfo

    @abstractmethod
    def get_authorization_url(self, user_id: int) -> str:
        """URL OAuth (ou équivalent) pour connecter le compte."""

    @abstractmethod
    def import_activities(self, user_id: int, since: datetime | None = None) -> list[ActivitySummary]:
        """Importe les activités passées (durée, distance, D+, FC, puissance, allure)."""

    @abstractmethod
    def sync_completed_activity(self, user_id: int, external_id: str) -> ActivitySummary | None:
        """Récupère les données réelles d'une activité juste terminée."""

    @abstractmethod
    def export_fueling_plan(self, user_id: int, plan_payload: dict) -> bool:
        """Exporte un plan nutritionnel vers la plateforme/montre.

        Ex. futur : SuuntoPlus Guide, champ de données Connect IQ, etc.
        """

    @abstractmethod
    def supports_watch_notifications(self) -> bool:
        """La plateforme permettra-t-elle des notifications sur la montre ?"""
