from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.technician_work_report_repository import (
    add_material,
    approve_report,
    create_work_report,
    delete_material,
    get_assignment_report,
    get_report,
    get_report_by_number,
    get_reports,
    return_report,
    submit_report,
    update_work_report,
    upload_report_photo,
)
from app.schemas.technician_work_report import (
    MaterialCreate,
    ReportApproveRequest,
    ReportReturnRequest,
    ReportSubmitRequest,
    TechnicianWorkReportResponse,
    WorkReportCreate,
    WorkReportUpdate,
)


router = APIRouter(
    prefix="/api/technician-reports",
    tags=["Technician Work Reports"],
)

BASE_DIR = Path(__file__).resolve().parents[2]


def workflow_error(
    error: ValueError,
) -> None:
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=str(error),
    ) from error


def database_error(
    db: Session,
    error: SQLAlchemyError,
    message: str,
) -> None:
    db.rollback()

    raise HTTPException(
        status_code=(
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ),
        detail=message,
    ) from error


@router.post(
    "",
    response_model=TechnicianWorkReportResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_report(
    data: WorkReportCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_work_report(
            db=db,
            data=data,
        )

    except ValueError as error:
        workflow_error(error)

    except SQLAlchemyError as error:
        database_error(
            db=db,
            error=error,
            message="Unable to create work report.",
        )


@router.get(
    "",
    response_model=list[
        TechnicianWorkReportResponse
    ],
)
def list_reports(
    report_status: str | None = Query(
        default=None,
        max_length=30,
    ),
    incident_id: int | None = Query(
        default=None,
        gt=0,
    ),
    technician_id: int | None = Query(
        default=None,
        gt=0,
    ),
    vendor_id: int | None = Query(
        default=None,
        gt=0,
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
    return get_reports(
        db=db,
        report_status=report_status,
        incident_id=incident_id,
        technician_id=technician_id,
        vendor_id=vendor_id,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/number/{report_number}",
    response_model=TechnicianWorkReportResponse,
)
def view_report_by_number(
    report_number: str,
    db: Session = Depends(get_db),
):
    report = get_report_by_number(
        db=db,
        report_number=report_number,
    )

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician report not found.",
        )

    return report


@router.get(
    "/assignment/{assignment_id}",
    response_model=TechnicianWorkReportResponse,
)
def view_assignment_report(
    assignment_id: int,
    db: Session = Depends(get_db),
):
    report = get_assignment_report(
        db=db,
        assignment_id=assignment_id,
    )

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment report not found.",
        )

    return report


@router.get(
    "/{report_id}",
    response_model=TechnicianWorkReportResponse,
)
def view_report(
    report_id: int,
    db: Session = Depends(get_db),
):
    report = get_report(
        db=db,
        report_id=report_id,
    )

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician report not found.",
        )

    return report


@router.put(
    "/{report_id}",
    response_model=TechnicianWorkReportResponse,
)
def edit_report(
    report_id: int,
    data: WorkReportUpdate,
    db: Session = Depends(get_db),
):
    report = get_report(
        db=db,
        report_id=report_id,
    )

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician report not found.",
        )

    try:
        return update_work_report(
            db=db,
            report=report,
            data=data,
        )

    except ValueError as error:
        workflow_error(error)

    except SQLAlchemyError as error:
        database_error(
            db=db,
            error=error,
            message="Unable to update work report.",
        )


@router.post(
    "/{report_id}/materials",
    response_model=TechnicianWorkReportResponse,
)
def create_report_material(
    report_id: int,
    technician_id: int = Query(gt=0),
    data: MaterialCreate = ...,
    db: Session = Depends(get_db),
):
    report = get_report(
        db=db,
        report_id=report_id,
    )

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician report not found.",
        )

    try:
        return add_material(
            db=db,
            report=report,
            technician_id=technician_id,
            data=data,
        )

    except ValueError as error:
        workflow_error(error)


@router.delete(
    "/{report_id}/materials/{material_id}",
    response_model=TechnicianWorkReportResponse,
)
def remove_report_material(
    report_id: int,
    material_id: int,
    technician_id: int = Query(gt=0),
    db: Session = Depends(get_db),
):
    report = get_report(
        db=db,
        report_id=report_id,
    )

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician report not found.",
        )

    try:
        return delete_material(
            db=db,
            report=report,
            material_id=material_id,
            technician_id=technician_id,
        )

    except ValueError as error:
        workflow_error(error)


@router.post(
    "/{report_id}/photos",
    response_model=TechnicianWorkReportResponse,
)
async def upload_photo(
    report_id: int,
    technician_id: int = Form(...),
    photo_type: str = Form(...),
    caption: str | None = Form(default=None),
    photo: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    report = get_report(
        db=db,
        report_id=report_id,
    )

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician report not found.",
        )

    try:
        return await upload_report_photo(
            db=db,
            report=report,
            technician_id=technician_id,
            photo_type=photo_type,
            caption=caption,
            upload_file=photo,
            base_directory=BASE_DIR,
        )

    except ValueError as error:
        workflow_error(error)


@router.post(
    "/{report_id}/submit",
    response_model=TechnicianWorkReportResponse,
)
def submit_technician_report(
    report_id: int,
    data: ReportSubmitRequest,
    db: Session = Depends(get_db),
):
    report = get_report(
        db=db,
        report_id=report_id,
    )

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician report not found.",
        )

    try:
        return submit_report(
            db=db,
            report=report,
            technician_id=data.technician_id,
        )

    except ValueError as error:
        workflow_error(error)


@router.post(
    "/{report_id}/approve",
    response_model=TechnicianWorkReportResponse,
)
def admin_approve_report(
    report_id: int,
    data: ReportApproveRequest,
    db: Session = Depends(get_db),
):
    report = get_report(
        db=db,
        report_id=report_id,
    )

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician report not found.",
        )

    try:
        return approve_report(
            db=db,
            report=report,
            reviewed_by_name=data.reviewed_by_name,
            remarks=data.remarks,
        )

    except ValueError as error:
        workflow_error(error)


@router.post(
    "/{report_id}/return",
    response_model=TechnicianWorkReportResponse,
)
def admin_return_report(
    report_id: int,
    data: ReportReturnRequest,
    db: Session = Depends(get_db),
):
    report = get_report(
        db=db,
        report_id=report_id,
    )

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Technician report not found.",
        )

    try:
        return return_report(
            db=db,
            report=report,
            reviewed_by_name=data.reviewed_by_name,
            remarks=data.remarks,
        )

    except ValueError as error:
        workflow_error(error)