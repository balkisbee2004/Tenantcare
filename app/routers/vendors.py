from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.vendor_repository import (
    create_vendor,
    deactivate_vendor,
    get_vendor,
    get_vendors,
    update_vendor,
)
from app.schemas.vendor import (
    VendorCreate,
    VendorResponse,
    VendorUpdate,
)


router = APIRouter(
    prefix="/api/vendors",
    tags=["Vendor Master"],
)


@router.post(
    "",
    response_model=VendorResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_vendor(
    vendor_data: VendorCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_vendor(
            db=db,
            vendor_data=vendor_data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.get(
    "",
    response_model=list[VendorResponse],
)
def list_vendors(
    search: str | None = Query(default=None),
    service_type: str | None = Query(default=None),
    city: str | None = Query(default=None),
    vendor_status: str | None = Query(
        default=None,
        alias="status",
    ),
    is_active: bool | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
    db: Session = Depends(get_db),
):
    return get_vendors(
        db=db,
        search=search,
        service_type=service_type,
        city=city,
        status=vendor_status,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{vendor_id}",
    response_model=VendorResponse,
)
def view_vendor(
    vendor_id: int,
    db: Session = Depends(get_db),
):
    vendor = get_vendor(db, vendor_id)

    if vendor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor not found.",
        )

    return vendor


@router.put(
    "/{vendor_id}",
    response_model=VendorResponse,
)
def edit_vendor(
    vendor_id: int,
    vendor_data: VendorUpdate,
    db: Session = Depends(get_db),
):
    vendor = get_vendor(db, vendor_id)

    if vendor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor not found.",
        )

    try:
        return update_vendor(
            db=db,
            vendor=vendor,
            vendor_data=vendor_data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.delete(
    "/{vendor_id}",
    response_model=VendorResponse,
)
def remove_vendor(
    vendor_id: int,
    db: Session = Depends(get_db),
):
    vendor = get_vendor(db, vendor_id)

    if vendor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor not found.",
        )

    return deactivate_vendor(
        db=db,
        vendor=vendor,
    )