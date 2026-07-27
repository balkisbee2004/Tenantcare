from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Response,
    status,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.service_mapping_repository import (
    create_service_mapping,
    delete_service_mapping,
    get_service_mapping,
    get_service_mapping_by_code,
    get_service_mappings,
    update_service_mapping,
)
from app.schemas.service_mapping import (
    ServiceMappingCreate,
    ServiceMappingResponse,
    ServiceMappingUpdate,
)


router = APIRouter(
    prefix="/api/service-mappings",
    tags=["Service Mapping"],
)


@router.post(
    "",
    response_model=ServiceMappingResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_mapping(
    data: ServiceMappingCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_service_mapping(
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
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create service mapping.",
        ) from error


@router.get(
    "",
    response_model=list[ServiceMappingResponse],
)
def list_mappings(
    search: str | None = Query(
        default=None,
        max_length=200,
    ),
    category_id: int | None = Query(
        default=None,
        gt=0,
    ),
    vendor_id: int | None = Query(
        default=None,
        gt=0,
    ),
    building_id: int | None = Query(
        default=None,
        gt=0,
    ),
    auto_assign: bool | None = Query(
        default=None,
    ),
    is_active: bool | None = Query(
        default=None,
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
    return get_service_mappings(
        db=db,
        search=search,
        category_id=category_id,
        vendor_id=vendor_id,
        building_id=building_id,
        auto_assign=auto_assign,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/code/{mapping_code}",
    response_model=ServiceMappingResponse,
)
def get_mapping_by_code(
    mapping_code: str,
    db: Session = Depends(get_db),
):
    mapping = get_service_mapping_by_code(
        db=db,
        mapping_code=mapping_code,
    )

    if mapping is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service mapping not found.",
        )

    return mapping


@router.get(
    "/{mapping_id}",
    response_model=ServiceMappingResponse,
)
def get_mapping(
    mapping_id: int,
    db: Session = Depends(get_db),
):
    mapping = get_service_mapping(
        db=db,
        mapping_id=mapping_id,
    )

    if mapping is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service mapping not found.",
        )

    return mapping


@router.put(
    "/{mapping_id}",
    response_model=ServiceMappingResponse,
)
def update_mapping(
    mapping_id: int,
    data: ServiceMappingUpdate,
    db: Session = Depends(get_db),
):
    try:
        return update_service_mapping(
            db=db,
            mapping_id=mapping_id,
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
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to update service mapping.",
        ) from error


@router.delete(
    "/{mapping_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_mapping(
    mapping_id: int,
    db: Session = Depends(get_db),
):
    try:
        delete_service_mapping(
            db=db,
            mapping_id=mapping_id,
        )

        return Response(
            status_code=status.HTTP_204_NO_CONTENT
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error

    except SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to delete service mapping.",
        ) from error