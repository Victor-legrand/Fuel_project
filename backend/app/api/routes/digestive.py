from fastapi import APIRouter

from app.api.deps import CurrentUser, SessionDep
from app.schemas.schemas import DigestiveProfileOut
from app.services.digestive_profile import recompute_user_digestive_profile

router = APIRouter(tags=["digestive"])


@router.get("/digestive-profile", response_model=DigestiveProfileOut)
def get_digestive_profile(user: CurrentUser, session: SessionDep) -> DigestiveProfileOut:
    """Profil digestif recalculé à la volée (déterministe et peu coûteux)."""
    profile = recompute_user_digestive_profile(session, user.id)
    return DigestiveProfileOut(
        carb_tolerance_score=profile.carb_tolerance_score,
        max_well_tolerated_carbs_per_hour=profile.max_well_tolerated_carbs_per_hour,
        recommended_next_carbs_per_hour=profile.recommended_next_carbs_per_hour,
        tolerated_products=profile.tolerated_products,
        problematic_products=profile.problematic_products,
        advice=profile.advice,
        activities_analyzed=profile.activities_analyzed,
        updated_at=profile.updated_at,
    )
