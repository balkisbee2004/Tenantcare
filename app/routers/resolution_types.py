from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.resolution_type_repository import (
    create_resolution_type,
    deactivate_resolution_type,
    get_resolution_type,
    get_resolution_types,
    update_resolution_type,
)
from app.schemas.resolution_type import (
    ResolutionTypeCreate,
    ResolutionTypeResponse,
    ResolutionTypeUpdate,
)


router = APIRouter(
    prefix="/api/resolution-types",
    tags=["Resolution Type Master"],
)


@router.post(
    "",
    response_model=ResolutionTypeResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_resolution_type(
    data: ResolutionTypeCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_resolution_type(db, data)

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error


@router.get(
    "",
    response_model=list[ResolutionTypeResponse],
)
def list_resolution_types(
    search: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return get_resolution_types(
        db=db,
        search=search,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{resolution_type_id}",
    response_model=ResolutionTypeResponse,
)
def view_resolution_type(
    resolution_type_id: int,
    db: Session = Depends(get_db),
):
    item = get_resolution_type(
        db,
        resolution_type_id,
    )

    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Resolution type not found.",
        )

    return item


@router.put(
    "/{resolution_type_id}",
    response_model=ResolutionTypeResponse,
)
def edit_resolution_type(
    resolution_type_id: int,
    data: ResolutionTypeUpdate,
    db: Session = Depends(get_db),
):
    item = get_resolution_type(
        db,
        resolution_type_id,
    )

    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Resolution type not found.",
        )

    try:
        return update_resolution_type(
            db,
            item,
            data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error),
        ) from error


@router.delete(
    "/{resolution_type_id}",
    response_model=ResolutionTypeResponse,
)
def remove_resolution_type(
    resolution_type_id: int,
    db: Session = Depends(get_db),
):
    item = get_resolution_type(
        db,
        resolution_type_id,
    )

    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Resolution type not found.",
        )

    return deactivate_resolution_type(
        db,
        item,
    )