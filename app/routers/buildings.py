from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.building_repository import (
    create_building,
    deactivate_building,
    get_building,
    get_buildings,
    update_building,
)
from app.schemas.building import (
    BuildingCreate,
    BuildingResponse,
    BuildingUpdate,
)

router = APIRouter(
    prefix="/api/buildings",
    tags=["Building Master"],
)


@router.post(
    "",
    response_model=BuildingResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_building(
    building_data: BuildingCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_building(db, building_data)

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.get(
    "",
    response_model=list[BuildingResponse],
)
def list_buildings(
    search: str | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return get_buildings(
        db=db,
        search=search,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{building_id}",
    response_model=BuildingResponse,
)
def view_building(
    building_id: int,
    db: Session = Depends(get_db),
):
    building = get_building(db, building_id)

    if not building:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Building not found.",
        )

    return building


@router.put(
    "/{building_id}",
    response_model=BuildingResponse,
)
def edit_building(
    building_id: int,
    building_data: BuildingUpdate,
    db: Session = Depends(get_db),
):
    building = get_building(db, building_id)

    if not building:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Building not found.",
        )

    try:
        return update_building(
            db=db,
            building=building,
            building_data=building_data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.delete(
    "/{building_id}",
    response_model=BuildingResponse,
)
def remove_building(
    building_id: int,
    db: Session = Depends(get_db),
):
    building = get_building(db, building_id)

    if not building:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Building not found.",
        )

    return deactivate_building(db, building)