from datetime import datetime, timezone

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
from app.repositories.dashboard_repository import (
    get_dashboard_summary,
    get_incidents_by_building,
    get_incidents_by_category,
    get_incidents_by_priority,
    get_incidents_by_status,
    get_monthly_incident_trend,
    get_technician_performance,
    get_vendor_performance,
)
from app.schemas.dashboard import (
    ChartResponse,
    DashboardSummaryResponse,
    MonthlyTrendResponse,
    TechnicianPerformanceResponse,
    VendorPerformanceResponse,
)


router = APIRouter(
    prefix="/api/dashboard",
    tags=["Admin Dashboard"],
)


def dashboard_database_error(
    db: Session,
    error: SQLAlchemyError,
) -> None:
    db.rollback()

    raise HTTPException(
        status_code=(
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ),
        detail=(
            "Unable to retrieve dashboard data."
        ),
    ) from error


@router.get(
    "/summary",
    response_model=DashboardSummaryResponse,
)
def dashboard_summary(
    db: Session = Depends(get_db),
):
    try:
        return get_dashboard_summary(db)

    except SQLAlchemyError as error:
        dashboard_database_error(
            db=db,
            error=error,
        )


@router.get(
    "/incidents-by-status",
    response_model=ChartResponse,
)
def incidents_by_status(
    db: Session = Depends(get_db),
):
    try:
        return {
            "items": get_incidents_by_status(
                db
            )
        }

    except SQLAlchemyError as error:
        dashboard_database_error(
            db=db,
            error=error,
        )


@router.get(
    "/incidents-by-priority",
    response_model=ChartResponse,
)
def incidents_by_priority(
    db: Session = Depends(get_db),
):
    try:
        return {
            "items": get_incidents_by_priority(
                db
            )
        }

    except SQLAlchemyError as error:
        dashboard_database_error(
            db=db,
            error=error,
        )


@router.get(
    "/incidents-by-category",
    response_model=ChartResponse,
)
def incidents_by_category(
    db: Session = Depends(get_db),
):
    try:
        return {
            "items": get_incidents_by_category(
                db
            )
        }

    except SQLAlchemyError as error:
        dashboard_database_error(
            db=db,
            error=error,
        )


@router.get(
    "/incidents-by-building",
    response_model=ChartResponse,
)
def incidents_by_building(
    db: Session = Depends(get_db),
):
    try:
        return {
            "items": get_incidents_by_building(
                db
            )
        }

    except SQLAlchemyError as error:
        dashboard_database_error(
            db=db,
            error=error,
        )


@router.get(
    "/monthly-trend",
    response_model=MonthlyTrendResponse,
)
def monthly_trend(
    year: int = Query(
        default_factory=lambda: (
            datetime.now(
                timezone.utc
            ).year
        ),
        ge=2000,
        le=2100,
    ),
    db: Session = Depends(get_db),
):
    try:
        return {
            "items": get_monthly_incident_trend(
                db=db,
                year=year,
            )
        }

    except SQLAlchemyError as error:
        dashboard_database_error(
            db=db,
            error=error,
        )


@router.get(
    "/technician-performance",
    response_model=TechnicianPerformanceResponse,
)
def technician_performance(
    limit: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
    db: Session = Depends(get_db),
):
    try:
        return {
            "items": get_technician_performance(
                db=db,
                limit=limit,
            )
        }

    except SQLAlchemyError as error:
        dashboard_database_error(
            db=db,
            error=error,
        )


@router.get(
    "/vendor-performance",
    response_model=VendorPerformanceResponse,
)
def vendor_performance(
    limit: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
    db: Session = Depends(get_db),
):
    try:
        return {
            "items": get_vendor_performance(
                db=db,
                limit=limit,
            )
        }

    except SQLAlchemyError as error:
        dashboard_database_error(
            db=db,
            error=error,
        )