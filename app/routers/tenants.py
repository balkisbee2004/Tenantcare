from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.tenant_repository import (
    create_tenant,
    deactivate_tenant,
    get_tenant,
    get_tenants,
    update_tenant,
)
from app.schemas.tenant import (
    TenantCreate,
    TenantDetailResponse,
    TenantUpdate,
)


router = APIRouter(
    prefix="/api/tenants",
    tags=["Tenant Master"],
)


@router.post(
    "",
    response_model=TenantDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_tenant(
    tenant_data: TenantCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_tenant(
            db=db,
            tenant_data=tenant_data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.get(
    "",
    response_model=list[TenantDetailResponse],
)
def list_tenants(
    search: str | None = Query(default=None),
    building_id: int | None = Query(
        default=None,
        gt=0,
    ),
    unit_id: int | None = Query(
        default=None,
        gt=0,
    ),
    tenant_status: str | None = Query(
        default=None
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
    return get_tenants(
        db=db,
        search=search,
        building_id=building_id,
        unit_id=unit_id,
        tenant_status=tenant_status,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{tenant_id}",
    response_model=TenantDetailResponse,
)
def view_tenant(
    tenant_id: int,
    db: Session = Depends(get_db),
):
    tenant = get_tenant(db, tenant_id)

    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found.",
        )

    return tenant


@router.put(
    "/{tenant_id}",
    response_model=TenantDetailResponse,
)
def edit_tenant(
    tenant_id: int,
    tenant_data: TenantUpdate,
    db: Session = Depends(get_db),
):
    tenant = get_tenant(db, tenant_id)

    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found.",
        )

    try:
        return update_tenant(
            db=db,
            tenant=tenant,
            tenant_data=tenant_data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error


@router.delete(
    "/{tenant_id}",
    response_model=TenantDetailResponse,
)
def remove_tenant(
    tenant_id: int,
    db: Session = Depends(get_db),
):
    tenant = get_tenant(db, tenant_id)

    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tenant not found.",
        )

    return deactivate_tenant(
        db=db,
        tenant=tenant,
    )