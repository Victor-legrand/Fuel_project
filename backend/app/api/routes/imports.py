"""Import de fichiers d'activités (GPX au MVP 2, FIT à venir)."""

from fastapi import APIRouter, HTTPException, UploadFile, status

from app.api.deps import CurrentUser, SessionDep
from app.models.entities import Activity
from app.models.enums import ActivityGoal, ActivityStatus, Intensity, Sport
from app.schemas.schemas import GPXImportResult
from app.services.gpx_import import GPXParseError, parse_gpx

router = APIRouter(prefix="/imports", tags=["imports"])

MAX_GPX_SIZE = 10 * 1024 * 1024  # 10 Mo


@router.post("/gpx", response_model=GPXImportResult, status_code=status.HTTP_201_CREATED)
async def import_gpx(
    file: UploadFile,
    user: CurrentUser,
    session: SessionDep,
    sport: Sport = Sport.running,
) -> GPXImportResult:
    content = await file.read()
    if len(content) > MAX_GPX_SIZE:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Fichier GPX trop volumineux")
    try:
        parsed = parse_gpx(content)
    except GPXParseError as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(error))

    activity = Activity(
        user_id=user.id,
        sport=sport,
        planned_duration_min=parsed.duration_min,
        planned_distance_km=parsed.distance_km,
        elevation_gain_m=parsed.elevation_gain_m,
        intensity=Intensity.moderate,
        start_time=parsed.start_time,
        goal=ActivityGoal.training,
        status=ActivityStatus.completed,
        started_at=parsed.start_time,
        completed_at=None,
        source="gpx",
    )
    session.add(activity)
    session.commit()
    session.refresh(activity)

    return GPXImportResult(
        activity_id=activity.id,
        duration_min=parsed.duration_min,
        distance_km=parsed.distance_km,
        elevation_gain_m=parsed.elevation_gain_m,
        message=f"Activité importée ({parsed.point_count} points GPS).",
    )
