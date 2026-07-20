from fastapi import APIRouter, HTTPException, status
from fastapi.responses import HTMLResponse
from sqlmodel import select

from app.api.deps import CurrentUser, SessionDep
from app.core.security import create_access_token, decode_access_token
from app.integrations import list_providers, strava
from app.models.entities import IntegrationAccount
from app.schemas.schemas import IntegrationStatusOut, StravaImportResult

router = APIRouter(prefix="/integrations", tags=["integrations"])


@router.get("/status", response_model=list[IntegrationStatusOut])
def integrations_status(user: CurrentUser, session: SessionDep) -> list[IntegrationStatusOut]:
    accounts = {
        a.provider.value: a
        for a in session.exec(
            select(IntegrationAccount).where(IntegrationAccount.user_id == user.id)
        ).all()
    }
    result = []
    for provider in list_providers():
        account = accounts.get(provider.info.provider)
        result.append(
            IntegrationStatusOut(
                provider=provider.info.provider,
                status=account.status.value if account else "disconnected",
                display_name=provider.info.display_name,
                available_in_mvp=provider.info.available_in_mvp,
                note=provider.info.note,
            )
        )
    return result


# ------------------------------------------------------------------- Strava


@router.get("/strava/connect")
def strava_connect(user: CurrentUser) -> dict:
    """Retourne l'URL d'autorisation Strava à ouvrir dans le navigateur.

    Le JWT de l'utilisateur transite dans `state` pour que le callback
    (requête du navigateur, sans header Authorization) retrouve le compte.
    """
    try:
        url = strava.build_authorize_url(state=create_access_token(user.id))
    except strava.StravaNotConfigured as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(error))
    return {"authorize_url": url}


@router.get("/strava/callback", response_class=HTMLResponse)
def strava_callback(session: SessionDep, code: str = "", state: str = "", error: str = "") -> str:
    """Callback OAuth Strava (ouvert par le navigateur, pas par l'app)."""
    page = (
        "<html><body style='font-family:-apple-system;background:#0D1117;color:#F0F6FC;"
        "display:flex;align-items:center;justify-content:center;height:100vh;text-align:center'>"
        "<div><h1>{title}</h1><p>{body}</p></div></body></html>"
    )
    if error:
        return page.format(title="❌ Connexion refusée", body="Tu as refusé l'accès Strava.")
    user_id = decode_access_token(state)
    if user_id is None:
        return page.format(title="❌ Session invalide", body="Relance la connexion depuis l'app.")
    try:
        strava.exchange_code(session, user_id, code)
    except Exception:
        return page.format(title="❌ Échec de connexion", body="Réessaie depuis l'app FuelPilot.")
    return page.format(
        title="✅ Strava connecté", body="Retourne dans FuelPilot et lance l'import."
    )


@router.post("/strava/import", response_model=StravaImportResult)
def strava_import(user: CurrentUser, session: SessionDep) -> StravaImportResult:
    try:
        imported = strava.import_activities(session, user.id)
    except strava.StravaNotConfigured as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error))
    message = (
        f"{imported} activité(s) importée(s) depuis Strava."
        if imported
        else "Aucune nouvelle activité à importer."
    )
    return StravaImportResult(imported=imported, message=message)
