from fastapi import APIRouter
from sqlmodel import select

from app.api.deps import CurrentUser, SessionDep
from app.integrations import list_providers
from app.models.entities import IntegrationAccount
from app.schemas.schemas import IntegrationStatusOut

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
