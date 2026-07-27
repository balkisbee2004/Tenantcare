from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.incident_sla_repository import (
    get_incident_sla,
    get_incident_slas,
    get_running_slas,
    get_sla_by_incident,
)
from app.schemas.incident_sla import (
    IncidentSLAResponse,
    SLARefreshResponse,
)
from app.services.sla_service import (
    refresh_all_running_slas,
    refresh_sla_status,
)


router = APIRouter(
    prefix="/api/incident-slas",
    tags=["Incident SLA Management"],
)


@router.get(
    "",
    response_model=list[IncidentSLAResponse],
)
def list_incident_slas(
    priority: str | None = Query(
        default=None,
        max_length=30,
    ),
    response_status: str | None = Query(
        default=None,
        max_length=30,
    ),
    resolution_status: str | None = Query(
        default=None,
        max_length=30,
    ),
    overall_status: str | None = Query(
        default=None,
        max_length=30,
    ),
    response_breached: bool | None = Query(
        default=None,
    ),
    resolution_breached: bool | None = Query(
        default=None,
    ),
    skip: int = Query(
        default=0,
        ge=0,
    ),
    limit: int = Query(
        default=100,
        ge=1,
        le=500,
    ),
    db: Session = Depends(get_db),
):
    records = get_incident_slas(
        db=db,
        priority=priority,
        response_status=response_status,
        resolution_status=resolution_status,
        overall_status=overall_status,
        response_breached=response_breached,
        resolution_breached=resolution_breached,
        skip=skip,
        limit=limit,
    )

    changed = False

    for sla in records:
        if (
            sla.response_status == "Running"
            or sla.resolution_status == "Running"
        ):
            refresh_sla_status(sla)
            changed = True

    if changed:
        db.commit()

    return records


@router.post(
    "/refresh",
    response_model=SLARefreshResponse,
)
def refresh_running_slas(
    db: Session = Depends(get_db),
):
    try:
        records = get_running_slas(db)

        count = refresh_all_running_slas(
            db=db,
            slas=records,
        )

        return SLARefreshResponse(
            refreshed_count=count,
            message=(
                f"{count} active SLA records refreshed."
            ),
        )

    except SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=(
                status.HTTP_500_INTERNAL_SERVER_ERROR
            ),
            detail="Unable to refresh SLA records.",
        ) from error


@router.get(
    "/incident/{incident_id}",
    response_model=IncidentSLAResponse,
)
def view_incident_sla(
    incident_id: int,
    db: Session = Depends(get_db),
):
    sla = get_sla_by_incident(
        db=db,
        incident_id=incident_id,
    )

    if sla is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="SLA record not found for this incident.",
        )

    refresh_sla_status(sla)
    db.commit()

    return sla


@router.get(
    "/{sla_id}",
    response_model=IncidentSLAResponse,
)
def view_sla(
    sla_id: int,
    db: Session = Depends(get_db),
):
    sla = get_incident_sla(
        db=db,
        sla_id=sla_id,
    )

    if sla is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident SLA record not found.",
        )

    refresh_sla_status(sla)
    db.commit()

    return sla