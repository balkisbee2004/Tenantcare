from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.technician_repository import (
    create_technician,
    deactivate_technician,
    get_technician,
    get_technicians,
    update_technician,
)
from app.schemas.technician import (
    TechnicianCreate,
    TechnicianDetailResponse,
    TechnicianUpdate,
)


router = APIRouter(
    prefix="/api/technicians",
    tags=["Technician Master"],
)


@router.post(
    "",
    response_model=TechnicianDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_technician(
    technician_data: TechnicianCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_technician(
            db=db,
            technician_data=technician_data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.get(
    "",
    response_model=list[TechnicianDetailResponse],
)
def list_technicians(
    search: str | None = Query(default=None),
    vendor_id: int | None = Query(
        default=None,
        gt=0,
    ),
    department: str | None = Query(default=None),
    active_status: str | None = Query(default=None),
    availability: str | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
    db: Session = Depends(get_db),
):
    return get_technicians(
        db=db,
        search=search,
        vendor_id=vendor_id,
        department=department,
        active_status=active_status,
        availability=availability,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/vendor/{vendor_id}",
    response_model=list[TechnicianDetailResponse],
)
def list_vendor_technicians(
    vendor_id: int,
    availability: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return get_technicians(
        db=db,
        vendor_id=vendor_id,
        availability=availability,
        is_active=True,
        skip=0,
        limit=100,
    )


@router.get(
    "/{technician_id}",
    response_model=TechnicianDetailResponse,
)
def view_technician(
    technician_id: int,
    db: Session = Depends(get_db),
):
    technician = get_technician(
        db,
        technician_id,
    )

    if technician is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician not found.",
        )

    return technician


@router.put(
    "/{technician_id}",
    response_model=TechnicianDetailResponse,
)
def edit_technician(
    technician_id: int,
    technician_data: TechnicianUpdate,
    db: Session = Depends(get_db),
):
    technician = get_technician(
        db,
        technician_id,
    )

    if technician is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician not found.",
        )

    try:
        return update_technician(
            db=db,
            technician=technician,
            technician_data=technician_data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.delete(
    "/{technician_id}",
    response_model=TechnicianDetailResponse,
)
def remove_technician(
    technician_id: int,
    db: Session = Depends(get_db),
):
    technician = get_technician(
        db,
        technician_id,
    )

    if technician is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician not found.",
        )

    return deactivate_technician(
        db=db,
        technician=technician,
    )