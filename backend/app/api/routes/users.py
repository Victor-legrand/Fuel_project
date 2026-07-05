from fastapi import APIRouter
from sqlmodel import select

from app.api.deps import CurrentUser, SessionDep
from app.models.entities import AthleteProfile
from app.schemas.schemas import MeOut, ProfileOut, ProfileUpdate

router = APIRouter(tags=["me"])


def _get_or_create_profile(session, user_id: int) -> AthleteProfile:
    profile = session.exec(
        select(AthleteProfile).where(AthleteProfile.user_id == user_id)
    ).first()
    if profile is None:
        profile = AthleteProfile(user_id=user_id)
        session.add(profile)
        session.commit()
        session.refresh(profile)
    return profile


@router.get("/me", response_model=MeOut)
def get_me(user: CurrentUser, session: SessionDep) -> MeOut:
    profile = _get_or_create_profile(session, user.id)
    return MeOut(id=user.id, email=user.email, profile=ProfileOut(**profile.model_dump()))


@router.put("/me/profile", response_model=ProfileOut)
def update_profile(body: ProfileUpdate, user: CurrentUser, session: SessionDep) -> ProfileOut:
    profile = _get_or_create_profile(session, user.id)
    for key, value in body.model_dump(exclude_unset=True).items():
        setattr(profile, key, value)
    session.add(profile)
    session.commit()
    session.refresh(profile)
    return ProfileOut(**profile.model_dump())
