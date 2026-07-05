"""Registre des providers d'intégration disponibles."""

from app.integrations.base import IntegrationProviderBase
from app.integrations.mock_providers import (
    AppleHealthProvider,
    CorosProvider,
    GarminProvider,
    StravaProvider,
    SuuntoProvider,
)

_PROVIDERS: dict[str, IntegrationProviderBase] = {
    p.info.provider: p
    for p in (
        GarminProvider(),
        CorosProvider(),
        SuuntoProvider(),
        StravaProvider(),
        AppleHealthProvider(),
    )
}


def get_provider(name: str) -> IntegrationProviderBase | None:
    return _PROVIDERS.get(name)


def list_providers() -> list[IntegrationProviderBase]:
    return list(_PROVIDERS.values())
