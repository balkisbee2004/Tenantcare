from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.incident_repository import (
    count_incidents,
    create_incident,
    delete_incident,
    get_incident,
    get_incident_by_ticket,
    get_incidents,
    update_incident,
)
from app.schemas.incident import (
    IncidentCreate,
    IncidentDeleteResponse,
    IncidentPageResponse,
    IncidentResponse,
    IncidentUpdate,
)


router = APIRouter(
    prefix="/api/incidents",
    tags=["Incident Management"],
)


@router.post(
    "",
    response_model=IncidentResponse,
    status_code=status.HTTP_201_CREATED,
)
def raise_incident(
    data: IncidentCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_incident(
            db=db,
            data=data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    except SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=(
                status.HTTP_500_INTERNAL_SERVER_ERROR
            ),
            detail="Unable to create incident.",
        ) from error


@router.get(
    "",
    response_model=IncidentPageResponse,
)
def list_all_incidents(
    search: str | None = Query(
        default=None,
        max_length=200,
    ),
    incident_status: str | None = Query(
        default=None,
        max_length=50,
    ),
    scope: str | None = Query(
        default=None,
        max_length=50,
    ),
    category_id: int | None = Query(
        default=None,
        gt=0,
    ),
    incident_type_id: int | None = Query(
        default=None,
        gt=0,
    ),
    priority: str | None = Query(
        default=None,
        max_length=30,
    ),
    tenant_id: int | None = Query(
        default=None,
        gt=0,
    ),
    building_id: int | None = Query(
        default=None,
        gt=0,
    ),
    unit_id: int | None = Query(
        default=None,
        gt=0,
    ),
    skip: int = Query(
        default=0,
        ge=0,
    ),
    limit: int = Query(
        default=20,
        ge=1,
        le=500,
    ),
    db: Session = Depends(get_db),
):
    filters = {
        "search": search,
        "incident_status": incident_status,
        "scope": scope,
        "category_id": category_id,
        "incident_type_id": incident_type_id,
        "priority": priority,
        "tenant_id": tenant_id,
        "building_id": building_id,
        "unit_id": unit_id,
    }

    return IncidentPageResponse(
        items=get_incidents(
            db=db,
            skip=skip,
            limit=limit,
            **filters,
        ),
        total=count_incidents(
            db=db,
            **filters,
        ),
        skip=skip,
        limit=limit,
    )


@router.get(
    "/ticket/{ticket_number}",
    response_model=IncidentResponse,
)
def view_incident_by_ticket(
    ticket_number: str,
    db: Session = Depends(get_db),
):
    incident = get_incident_by_ticket(
        db=db,
        ticket_number=ticket_number,
    )

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident ticket not found.",
        )

    return incident


@router.get(
    "/{incident_id}",
    response_model=IncidentResponse,
)
def view_incident(
    incident_id: int,
    db: Session = Depends(get_db),
):
    incident = get_incident(
        db=db,
        incident_id=incident_id,
    )

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found.",
        )

    return incident


@router.patch(
    "/{incident_id}",
    response_model=IncidentResponse,
)
def edit_incident(
    incident_id: int,
    data: IncidentUpdate,
    db: Session = Depends(get_db),
):
    try:
        incident = update_incident(
            db=db,
            incident_id=incident_id,
            data=data,
        )

        if incident is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Incident not found.",
            )

        return incident

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    except SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=(
                status.HTTP_500_INTERNAL_SERVER_ERROR
            ),
            detail="Unable to update incident.",
        ) from error


@router.delete(
    "/{incident_id}",
    response_model=IncidentDeleteResponse,
)
def remove_incident(
    incident_id: int,
    db: Session = Depends(get_db),
):
    try:
        deleted = delete_incident(
            db=db,
            incident_id=incident_id,
        )

        if deleted is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Incident not found.",
            )

        deleted_id, ticket_number = deleted

        return IncidentDeleteResponse(
            message="Incident deleted successfully.",
            incident_id=deleted_id,
            ticket_number=ticket_number,
        )

    except IntegrityError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Incident cannot be deleted because "
                "related transaction records exist."
            ),
        ) from error

    except SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=(
                status.HTTP_500_INTERNAL_SERVER_ERROR
            ),
            detail="Unable to delete incident.",
        ) from error
