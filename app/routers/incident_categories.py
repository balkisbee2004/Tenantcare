from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.incident_category_repository import (
    create_incident_category,
    get_incident_categories,
    get_incident_category,
    get_incident_category_by_code,
    soft_delete_incident_category,
    update_incident_category,
)
from app.schemas.incident_category import (
    IncidentCategoryCreate,
    IncidentCategoryResponse,
    IncidentCategoryUpdate,
)


router = APIRouter(
    prefix="/api/incident-categories",
    tags=["Incident Category Master"],
)


@router.post(
    "",
    response_model=IncidentCategoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_category(
    data: IncidentCategoryCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_incident_category(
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
    response_model=list[IncidentCategoryResponse],
)
def list_categories(
    search: str | None = Query(
        default=None,
        max_length=100,
    ),
    active_only: bool = False,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(
        default=100,
        ge=1,
        le=500,
    ),
    db: Session = Depends(get_db),
):
    return get_incident_categories(
        db=db,
        search=search,
        active_only=active_only,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/code/{category_code}",
    response_model=IncidentCategoryResponse,
)
def view_category_by_code(
    category_code: str,
    db: Session = Depends(get_db),
):
    category = get_incident_category_by_code(
        db=db,
        category_code=category_code,
    )

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident category not found.",
        )

    return category


@router.get(
    "/{category_id}",
    response_model=IncidentCategoryResponse,
)
def view_category(
    category_id: int,
    db: Session = Depends(get_db),
):
    category = get_incident_category(
        db=db,
        category_id=category_id,
    )

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident category not found.",
        )

    return category


@router.patch(
    "/{category_id}",
    response_model=IncidentCategoryResponse,
)
def update_category(
    category_id: int,
    data: IncidentCategoryUpdate,
    db: Session = Depends(get_db),
):
    category = get_incident_category(
        db=db,
        category_id=category_id,
    )

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident category not found.",
        )

    try:
        return update_incident_category(
            db=db,
            category=category,
            data=data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.delete(
    "/{category_id}",
    response_model=IncidentCategoryResponse,
)
def delete_category(
    category_id: int,
    db: Session = Depends(get_db),
):
    category = get_incident_category(
        db=db,
        category_id=category_id,
    )

    if category is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident category not found.",
        )

    try:
        return soft_delete_incident_category(
            db=db,
            category=category,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error