from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.incident_type_repository import (
    create_incident_type,
    get_incident_type,
    get_incident_type_by_code,
    get_incident_types,
    soft_delete_incident_type,
    update_incident_type,
)
from app.schemas.incident_type import (
    IncidentTypeCreate,
    IncidentTypeResponse,
    IncidentTypeUpdate,
)


router = APIRouter(
    prefix="/api/incident-types",
    tags=["Incident Type Master"],
)


@router.post(
    "",
    response_model=IncidentTypeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_type(
    data: IncidentTypeCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_incident_type(
            db=db,
            data=data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.get(
    "",
    response_model=list[
        IncidentTypeResponse
    ],
)
def list_types(
    search: str | None = Query(
        default=None,
        max_length=150,
    ),
    category_id: int | None = Query(
        default=None,
        gt=0,
    ),
    active_only: bool = False,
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
    return get_incident_types(
        db=db,
        search=search,
        category_id=category_id,
        active_only=active_only,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/code/{type_code}",
    response_model=IncidentTypeResponse,
)
def view_type_by_code(
    type_code: str,
    db: Session = Depends(get_db),
):
    incident_type = (
        get_incident_type_by_code(
            db=db,
            type_code=type_code,
        )
    )

    if incident_type is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident type not found.",
        )

    return incident_type


@router.get(
    "/category/{category_id}",
    response_model=list[
        IncidentTypeResponse
    ],
)
def list_types_by_category(
    category_id: int,
    active_only: bool = True,
    db: Session = Depends(get_db),
):
    return get_incident_types(
        db=db,
        category_id=category_id,
        active_only=active_only,
        skip=0,
        limit=100,
    )


@router.get(
    "/{incident_type_id}",
    response_model=IncidentTypeResponse,
)
def view_type(
    incident_type_id: int,
    db: Session = Depends(get_db),
):
    incident_type = get_incident_type(
        db=db,
        incident_type_id=incident_type_id,
    )

    if incident_type is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident type not found.",
        )

    return incident_type


@router.patch(
    "/{incident_type_id}",
    response_model=IncidentTypeResponse,
)
def update_type(
    incident_type_id: int,
    data: IncidentTypeUpdate,
    db: Session = Depends(get_db),
):
    incident_type = get_incident_type(
        db=db,
        incident_type_id=incident_type_id,
    )

    if incident_type is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident type not found.",
        )

    try:
        return update_incident_type(
            db=db,
            incident_type=incident_type,
            data=data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.delete(
    "/{incident_type_id}",
    response_model=IncidentTypeResponse,
)
def delete_type(
    incident_type_id: int,
    db: Session = Depends(get_db),
):
    incident_type = get_incident_type(
        db=db,
        incident_type_id=incident_type_id,
    )

    if incident_type is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident type not found.",
        )

    try:
        return soft_delete_incident_type(
            db=db,
            incident_type=incident_type,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error