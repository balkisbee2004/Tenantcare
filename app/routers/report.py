from datetime import datetime

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.report_repository import (
    get_building_report,
    get_incident_report,
    get_sla_report,
    get_technician_report,
    get_unit_report,
    get_vendor_report,
)
from app.schemas.report import (
    BuildingReportResponse,
    IncidentReportResponse,
    SLAReportResponse,
    TechnicianReportResponse,
    UnitReportResponse,
    VendorReportResponse,
)


router = APIRouter(
    prefix="/api/reports",
    tags=["Reports"],
)


def report_database_error(
    db: Session,
    error: Exception,
) -> None:
    db.rollback()

    raise HTTPException(
        status_code=(
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ),
        detail="Unable to generate report.",
    ) from error


@router.get(
    "/incidents",
    response_model=IncidentReportResponse,
)
def incident_report(
    date_from: datetime | None = Query(
        default=None,
    ),
    date_to: datetime | None = Query(
        default=None,
    ),
    building_id: int | None = Query(
        default=None,
        ge=1,
    ),
    unit_id: int | None = Query(
        default=None,
        ge=1,
    ),
    tenant_id: int | None = Query(
        default=None,
        ge=1,
    ),
    category_id: int | None = Query(
        default=None,
        ge=1,
    ),
    incident_type_id: int | None = Query(
        default=None,
        ge=1,
    ),
    technician_id: int | None = Query(
        default=None,
        ge=1,
    ),
    vendor_id: int | None = Query(
        default=None,
        ge=1,
    ),
    priority: str | None = Query(
        default=None,
        max_length=30,
    ),
    incident_status: str | None = Query(
        default=None,
        max_length=50,
    ),
    sla_status: str | None = Query(
        default=None,
        max_length=30,
    ),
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
    if (
        date_from is not None
        and date_to is not None
        and date_from > date_to
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "date_from cannot be after date_to."
            ),
        )

    try:
        return get_incident_report(
            db=db,
            date_from=date_from,
            date_to=date_to,
            building_id=building_id,
            unit_id=unit_id,
            tenant_id=tenant_id,
            category_id=category_id,
            incident_type_id=incident_type_id,
            technician_id=technician_id,
            vendor_id=vendor_id,
            priority=priority,
            incident_status=incident_status,
            sla_status=sla_status,
            skip=skip,
            limit=limit,
        )

    except (
        SQLAlchemyError,
        AttributeError,
    ) as error:
        report_database_error(
            db=db,
            error=error,
        )


@router.get(
    "/buildings",
    response_model=BuildingReportResponse,
)
def building_report(
    db: Session = Depends(get_db),
):
    try:
        return {
            "items": get_building_report(db)
        }

    except (
        SQLAlchemyError,
        AttributeError,
    ) as error:
        report_database_error(
            db=db,
            error=error,
        )


@router.get(
    "/units",
    response_model=UnitReportResponse,
)
def unit_report(
    building_id: int | None = Query(
        default=None,
        ge=1,
    ),
    db: Session = Depends(get_db),
):
    try:
        return {
            "items": get_unit_report(
                db=db,
                building_id=building_id,
            )
        }

    except (
        SQLAlchemyError,
        AttributeError,
    ) as error:
        report_database_error(
            db=db,
            error=error,
        )


@router.get(
    "/technicians",
    response_model=TechnicianReportResponse,
)
def technician_report(
    vendor_id: int | None = Query(
        default=None,
        ge=1,
    ),
    db: Session = Depends(get_db),
):
    try:
        return {
            "items": get_technician_report(
                db=db,
                vendor_id=vendor_id,
            )
        }

    except (
        SQLAlchemyError,
        AttributeError,
    ) as error:
        report_database_error(
            db=db,
            error=error,
        )


@router.get(
    "/vendors",
    response_model=VendorReportResponse,
)
def vendor_report(
    db: Session = Depends(get_db),
):
    try:
        return {
            "items": get_vendor_report(db)
        }

    except (
        SQLAlchemyError,
        AttributeError,
    ) as error:
        report_database_error(
            db=db,
            error=error,
        )


@router.get(
    "/sla",
    response_model=SLAReportResponse,
)
def sla_report(
    priority: str | None = Query(
        default=None,
        max_length=30,
    ),
    overall_status: str | None = Query(
        default=None,
        max_length=30,
    ),
    breached_only: bool = Query(
        default=False,
    ),
    db: Session = Depends(get_db),
):
    try:
        return get_sla_report(
            db=db,
            priority=priority,
            overall_status=overall_status,
            breached_only=breached_only,
        )

    except (
        SQLAlchemyError,
        AttributeError,
    ) as error:
        report_database_error(
            db=db,
            error=error,
        )