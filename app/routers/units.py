from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload
from app.models.unit import Unit
from app.database.session import get_db
from app.repositories.unit_repository import (
    create_unit,
    deactivate_unit,
    get_unit,
    get_units,
    update_unit,
)
from app.schemas.unit import (
    UnitCreate,
    UnitDetailResponse,
    UnitUpdate,
)

router = APIRouter(
    prefix="/api/units",
    tags=["Unit Master"],
)


@router.post(
    "",
    response_model=UnitDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_unit(
    unit_data: UnitCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_unit(
            db=db,
            unit_data=unit_data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.get(
    "",
    response_model=list[UnitDetailResponse],
)
def list_units(
    search: str | None = Query(default=None),
    building_id: int | None = Query(
        default=None,
        gt=0,
    ),
    unit_type: str | None = Query(default=None),
    occupancy_status: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
    db: Session = Depends(get_db),
):
    return get_units(
        db=db,
        search=search,
        building_id=building_id,
        unit_type=unit_type,
        occupancy_status=occupancy_status,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{unit_id}",
    response_model=UnitDetailResponse,
)
def view_unit(
    unit_id: int,
    db: Session = Depends(get_db),
):
    unit = get_unit(db, unit_id)

    if unit is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unit not found.",
        )

    return unit


@router.put(
    "/{unit_id}",
    response_model=UnitDetailResponse,
)
def edit_unit(
    unit_id: int,
    unit_data: UnitUpdate,
    db: Session = Depends(get_db),
):
    unit = get_unit(db, unit_id)

    if unit is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unit not found.",
        )

    try:
        return update_unit(
            db=db,
            unit=unit,
            unit_data=unit_data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.delete(
    "/{unit_id}",
    response_model=UnitDetailResponse,
)
def remove_unit(
    unit_id: int,
    db: Session = Depends(get_db),
):
    unit = get_unit(db, unit_id)

    if unit is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unit not found.",
        )

    return deactivate_unit(
        db=db,
        unit=unit,
    )

@router.get(
    "/building/{building_id}",
)
def get_units_by_building(
    building_id: int,
    vacant_only: bool = False,
    db: Session = Depends(get_db),
):
    query = (
        select(Unit)
        .options(joinedload(Unit.building))
        .where(
            Unit.building_id == building_id,
            Unit.is_active.is_(True),
        )
    )

    if vacant_only:
        query = query.where(
            Unit.occupancy_status == "Vacant"
        )

    query = query.order_by(
        Unit.floor.asc(),
        Unit.unit_number.asc(),
    )

    units = db.execute(query).scalars().unique().all()

    return [
        {
            "id": unit.id,
            "unit_code": unit.unit_code,
            "building_id": unit.building_id,
            "building_code": unit.building.building_code,
            "building_name": unit.building.building_name,
            "floor": unit.floor,
            "unit_number": unit.unit_number,
            "unit_type": unit.unit_type,
            "occupancy_status": unit.occupancy_status,
        }
        for unit in units
    ]