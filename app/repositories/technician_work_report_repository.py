from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import (
    Session,
    joinedload,
    selectinload,
)

from app.models.incident import (
    Incident,
    IncidentHistory,
)
from app.models.incident_assignment import IncidentAssignment
from app.models.technician import Technician
from app.models.technician_material_used import (
    TechnicianMaterialUsed,
)
from app.models.technician_report_photo import (
    TechnicianReportPhoto,
)
from app.models.technician_work_report import (
    TechnicianWorkReport,
)
from app.schemas.technician_work_report import (
    MaterialCreate,
    WorkReportCreate,
    WorkReportUpdate,
)

from app.services.sla_service import complete_resolution_sla
from app.services.notification_service import (
    notify_report_approved,
    notify_report_returned,
)

ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
}

MAX_FILE_SIZE = 10 * 1024 * 1024


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def report_load_options():
    return (
        joinedload(
            TechnicianWorkReport.incident
        ).joinedload(Incident.history),
        joinedload(
            TechnicianWorkReport.incident
        ).joinedload(Incident.tenant),
        joinedload(
            TechnicianWorkReport.incident
        ).joinedload(Incident.building),
        joinedload(
            TechnicianWorkReport.incident
        ).joinedload(Incident.unit),
        joinedload(
            TechnicianWorkReport.incident
        ).joinedload(Incident.category),
        joinedload(
            TechnicianWorkReport.incident
        ).joinedload(Incident.incident_type),
        joinedload(
            TechnicianWorkReport.assignment
        ).joinedload(IncidentAssignment.vendor),
        joinedload(
            TechnicianWorkReport.assignment
        ).joinedload(IncidentAssignment.technician),
        joinedload(
            TechnicianWorkReport.technician
        ).joinedload(Technician.vendor),
        selectinload(
            TechnicianWorkReport.materials
        ),
        selectinload(
            TechnicianWorkReport.photos
        ),
    )


def get_report(
    db: Session,
    report_id: int,
) -> TechnicianWorkReport | None:
    query = (
        select(TechnicianWorkReport)
        .options(*report_load_options())
        .where(
            TechnicianWorkReport.id == report_id
        )
    )

    return (
        db.execute(query)
        .scalars()
        .unique()
        .one_or_none()
    )


def get_report_by_number(
    db: Session,
    report_number: str,
) -> TechnicianWorkReport | None:
    query = (
        select(TechnicianWorkReport)
        .options(*report_load_options())
        .where(
            TechnicianWorkReport.report_number
            == report_number.strip().upper()
        )
    )

    return (
        db.execute(query)
        .scalars()
        .unique()
        .one_or_none()
    )


def get_assignment_report(
    db: Session,
    assignment_id: int,
) -> TechnicianWorkReport | None:
    query = (
        select(TechnicianWorkReport)
        .options(*report_load_options())
        .where(
            TechnicianWorkReport.assignment_id
            == assignment_id
        )
    )

    return (
        db.execute(query)
        .scalars()
        .unique()
        .one_or_none()
    )


def get_reports(
    db: Session,
    report_status: str | None = None,
    incident_id: int | None = None,
    technician_id: int | None = None,
    vendor_id: int | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[TechnicianWorkReport]:
    query = (
        select(TechnicianWorkReport)
        .join(
            IncidentAssignment,
            TechnicianWorkReport.assignment_id
            == IncidentAssignment.id,
        )
        .options(*report_load_options())
    )

    if report_status:
        query = query.where(
            TechnicianWorkReport.report_status
            == report_status
        )

    if incident_id is not None:
        query = query.where(
            TechnicianWorkReport.incident_id
            == incident_id
        )

    if technician_id is not None:
        query = query.where(
            TechnicianWorkReport.technician_id
            == technician_id
        )

    if vendor_id is not None:
        query = query.where(
            IncidentAssignment.vendor_id
            == vendor_id
        )

    query = (
        query
        .order_by(
            TechnicianWorkReport.created_at.desc()
        )
        .offset(skip)
        .limit(limit)
    )

    return list(
        db.execute(query)
        .scalars()
        .unique()
        .all()
    )


def generate_report_number(
    db: Session,
) -> str:
    latest_report = db.scalar(
        select(
            TechnicianWorkReport.report_number
        )
        .order_by(
            TechnicianWorkReport.id.desc()
        )
        .limit(1)
    )

    if latest_report is None:
        return "RPT-000001"

    try:
        latest_number = int(
            latest_report.replace(
                "RPT-",
                "",
            )
        )
    except ValueError:
        latest_number = 0

    return f"RPT-{latest_number + 1:06d}"


def calculate_labour_minutes(
    assignment: IncidentAssignment,
) -> int | None:
    if (
        assignment.work_started_at is None
        or assignment.work_completed_at is None
    ):
        return None

    duration = (
        assignment.work_completed_at
        - assignment.work_started_at
    )

    return max(
        int(duration.total_seconds() // 60),
        0,
    )


def add_incident_history(
    db: Session,
    incident: Incident,
    event_type: str,
    changed_by_role: str,
    changed_by_name: str,
    remarks: str | None,
    old_status: str | None = None,
    new_status: str | None = None,
) -> None:
    db.add(
        IncidentHistory(
            incident_id=incident.id,
            event_type=event_type,
            old_status=old_status,
            new_status=new_status,
            changed_by_role=changed_by_role,
            changed_by_name=changed_by_name,
            remarks=remarks,
        )
    )


def validate_assignment_for_report(
    assignment: IncidentAssignment,
    technician_id: int,
) -> None:
    if assignment.technician_id != technician_id:
        raise ValueError(
            "Assignment does not belong to this technician."
        )

    if assignment.assignment_status != "Completed":
        raise ValueError(
            "Work must be completed before creating the report."
        )

    if assignment.work_completed_at is None:
        raise ValueError(
            "Work completion time is missing."
        )


def create_work_report(
    db: Session,
    data: WorkReportCreate,
) -> TechnicianWorkReport:
    assignment = db.scalar(
        select(IncidentAssignment)
        .options(
            joinedload(IncidentAssignment.incident),
            joinedload(IncidentAssignment.technician),
        )
        .where(
            IncidentAssignment.id
            == data.assignment_id
        )
    )

    if assignment is None:
        raise ValueError(
            "Incident assignment not found."
        )

    validate_assignment_for_report(
        assignment=assignment,
        technician_id=data.technician_id,
    )

    existing_report = db.scalar(
        select(TechnicianWorkReport)
        .where(
            TechnicianWorkReport.assignment_id
            == assignment.id
        )
    )

    if existing_report is not None:
        raise ValueError(
            "A report already exists for this assignment."
        )

    follow_up_required = (
        data.resolution_result
        == "Follow-up Required"
    )

    report = TechnicianWorkReport(
        report_number=generate_report_number(db),
        assignment_id=assignment.id,
        incident_id=assignment.incident_id,
        technician_id=data.technician_id,
        findings=data.findings,
        work_performed=data.work_performed,
        recommendation=data.recommendation,
        completion_notes=data.completion_notes,
        resolution_result=data.resolution_result,
        follow_up_required=follow_up_required,
        follow_up_reason=data.follow_up_reason,
        preferred_follow_up_date=(
            data.preferred_follow_up_date
        ),
        labour_minutes=calculate_labour_minutes(
            assignment
        ),
        report_status="Draft",
    )

    try:
        db.add(report)
        db.flush()

        for material_data in data.materials:
            db.add(
                TechnicianMaterialUsed(
                    report_id=report.id,
                    **material_data.model_dump(),
                )
            )

        incident = assignment.incident
        old_status = incident.status

        incident.status = "Report Draft"
        incident.last_updated_by_role = "Technician"
        incident.last_updated_by_name = (
            assignment.technician.technician_name
        )

        add_incident_history(
            db=db,
            incident=incident,
            event_type="Technician Report Created",
            old_status=old_status,
            new_status=incident.status,
            changed_by_role="Technician",
            changed_by_name=(
                assignment.technician.technician_name
            ),
            remarks=(
                f"Draft report {report.report_number} "
                "was created."
            ),
        )

        db.commit()

    except Exception:
        db.rollback()
        raise

    return get_report(
        db=db,
        report_id=report.id,
    )


def update_work_report(
    db: Session,
    report: TechnicianWorkReport,
    data: WorkReportUpdate,
) -> TechnicianWorkReport:
    if report.technician_id != data.technician_id:
        raise ValueError(
            "Report does not belong to this technician."
        )

    if report.report_status not in {
        "Draft",
        "Returned",
    }:
        raise ValueError(
            "Only draft or returned reports can be edited."
        )

    update_data = data.model_dump(
        exclude_unset=True,
        exclude={"technician_id"},
    )

    for field, value in update_data.items():
        setattr(report, field, value)

    report.follow_up_required = (
        report.resolution_result
        == "Follow-up Required"
    )

    if report.follow_up_required:
        if not report.follow_up_reason:
            raise ValueError(
                "Follow-up reason is required."
            )

        if report.preferred_follow_up_date is None:
            raise ValueError(
                "Preferred follow-up date is required."
            )
    else:
        report.follow_up_reason = None
        report.preferred_follow_up_date = None

    if report.report_status == "Returned":
        report.report_status = "Draft"

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    return get_report(
        db=db,
        report_id=report.id,
    )


def add_material(
    db: Session,
    report: TechnicianWorkReport,
    technician_id: int,
    data: MaterialCreate,
) -> TechnicianWorkReport:
    if report.technician_id != technician_id:
        raise ValueError(
            "Report does not belong to this technician."
        )

    if report.report_status not in {
        "Draft",
        "Returned",
    }:
        raise ValueError(
            "Materials cannot be changed after submission."
        )

    material = TechnicianMaterialUsed(
        report_id=report.id,
        **data.model_dump(),
    )

    try:
        db.add(material)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return get_report(
        db=db,
        report_id=report.id,
    )


def delete_material(
    db: Session,
    report: TechnicianWorkReport,
    material_id: int,
    technician_id: int,
) -> TechnicianWorkReport:
    if report.technician_id != technician_id:
        raise ValueError(
            "Report does not belong to this technician."
        )

    if report.report_status not in {
        "Draft",
        "Returned",
    }:
        raise ValueError(
            "Materials cannot be changed after submission."
        )

    material = db.scalar(
        select(TechnicianMaterialUsed)
        .where(
            TechnicianMaterialUsed.id
            == material_id,
            TechnicianMaterialUsed.report_id
            == report.id,
        )
    )

    if material is None:
        raise ValueError("Material record not found.")

    try:
        db.delete(material)
        db.commit()
    except Exception:
        db.rollback()
        raise

    return get_report(
        db=db,
        report_id=report.id,
    )


async def upload_report_photo(
    db: Session,
    report: TechnicianWorkReport,
    technician_id: int,
    photo_type: str,
    caption: str | None,
    upload_file: UploadFile,
    base_directory: Path,
) -> TechnicianWorkReport:
    if report.technician_id != technician_id:
        raise ValueError(
            "Report does not belong to this technician."
        )

    if report.report_status not in {
        "Draft",
        "Returned",
    }:
        raise ValueError(
            "Photos cannot be uploaded after submission."
        )

    if photo_type not in {
        "Before",
        "Completed Work",
        "Extra",
    }:
        raise ValueError("Invalid photo type.")

    if upload_file.content_type not in ALLOWED_IMAGE_TYPES:
        raise ValueError(
            "Only JPEG, PNG and WEBP images are allowed."
        )

    file_content = await upload_file.read()

    if not file_content:
        raise ValueError("Uploaded image is empty.")

    if len(file_content) > MAX_FILE_SIZE:
        raise ValueError(
            "Image size cannot exceed 10 MB."
        )

    extension = Path(
        upload_file.filename or "image.jpg"
    ).suffix.lower()

    if extension not in {
        ".jpg",
        ".jpeg",
        ".png",
        ".webp",
    }:
        extension = ".jpg"

    report_directory = (
        base_directory
        / "app"
        / "static"
        / "uploads"
        / "technician_reports"
        / report.report_number
    )

    report_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    stored_filename = (
        f"{uuid4().hex}{extension}"
    )

    destination = (
        report_directory
        / stored_filename
    )

    destination.write_bytes(file_content)

    relative_path = (
        f"/static/uploads/technician_reports/"
        f"{report.report_number}/"
        f"{stored_filename}"
    )

    photo = TechnicianReportPhoto(
        report_id=report.id,
        photo_type=photo_type,
        original_filename=(
            upload_file.filename
            or stored_filename
        ),
        stored_filename=stored_filename,
        file_path=relative_path,
        content_type=upload_file.content_type,
        caption=(
            caption.strip()
            if caption and caption.strip()
            else None
        ),
    )

    try:
        db.add(photo)
        db.commit()
    except Exception:
        db.rollback()

        if destination.exists():
            destination.unlink()

        raise

    return get_report(
        db=db,
        report_id=report.id,
    )


def submit_report(
    db: Session,
    report: TechnicianWorkReport,
    technician_id: int,
) -> TechnicianWorkReport:
    if report.technician_id != technician_id:
        raise ValueError(
            "Report does not belong to this technician."
        )

    if report.report_status not in {
        "Draft",
        "Returned",
    }:
        raise ValueError(
            "Only draft or returned reports can be submitted."
        )

    completed_photos = [
        photo
        for photo in report.photos
        if photo.photo_type == "Completed Work"
    ]

    if not completed_photos:
        raise ValueError(
            "At least one completed work photo is required."
        )

    if report.follow_up_required:
        if not report.follow_up_reason:
            raise ValueError(
                "Follow-up reason is required."
            )

        if report.preferred_follow_up_date is None:
            raise ValueError(
                "Preferred follow-up date is required."
            )

    now = utc_now()
    incident = report.incident
    technician = report.technician

    old_status = incident.status

    report.report_status = "Submitted"
    report.submitted_at = now
    report.returned_at = None
    report.reviewed_by_role = None
    report.reviewed_by_name = None
    report.review_remarks = None

    incident.status = "Report Pending Approval"
    incident.last_updated_by_role = "Technician"
    incident.last_updated_by_name = (
        technician.technician_name
    )

    add_incident_history(
        db=db,
        incident=incident,
        event_type="Technician Report Submitted",
        old_status=old_status,
        new_status=incident.status,
        changed_by_role="Technician",
        changed_by_name=technician.technician_name,
        remarks=(
            f"Report {report.report_number} "
            "submitted for admin approval."
        ),
    )

    try:
        notify_report_returned(
            db=db,
            incident=incident,
            technician=technician,
            reason=report.review_remarks,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return get_report(
        db=db,
        report_id=report.id,
    )


def approve_report(
    db: Session,
    report: TechnicianWorkReport,
    reviewed_by_name: str,
    remarks: str | None,
) -> TechnicianWorkReport:
    if report.report_status != "Submitted":
        raise ValueError(
            "Only submitted reports can be approved."
        )

    now = utc_now()
    incident = report.incident
    technician = report.technician

    old_status = incident.status

    report.report_status = "Approved"
    report.approved_at = now
    report.reviewed_by_role = "Admin"
    report.reviewed_by_name = (
        reviewed_by_name.strip()
    )
    report.review_remarks = (
        remarks.strip()
        if remarks and remarks.strip()
        else None
    )

    incident.status = "Resolved"
    incident.verified_at = now
    incident.resolved_at = now
    incident.last_updated_by_role = "Admin"
    incident.last_updated_by_name = (
        reviewed_by_name.strip()
    )

    technician.availability = "Available"

    complete_resolution_sla(
        db=db,
        incident=incident,
        completed_at=now,
        changed_by_role="Admin",
        changed_by_name=reviewed_by_name.strip(),
    )

    add_incident_history(
        db=db,
        incident=incident,
        event_type="Technician Report Approved",
        old_status=old_status,
        new_status=incident.status,
        changed_by_role="Admin",
        changed_by_name=reviewed_by_name.strip(),
        remarks=(
            report.review_remarks
            or (
                f"Report {report.report_number} "
                "approved and incident resolved."
            )
        ),
    )

    try:
        notify_report_approved(
            db=db,
            incident=incident,
            technician=technician,
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return get_report(
        db=db,
        report_id=report.id,
    )


def return_report(
    db: Session,
    report: TechnicianWorkReport,
    reviewed_by_name: str,
    remarks: str,
) -> TechnicianWorkReport:
    if report.report_status != "Submitted":
        raise ValueError(
            "Only submitted reports can be returned."
        )

    now = utc_now()
    incident = report.incident
    technician = report.technician

    old_status = incident.status

    report.report_status = "Returned"
    report.returned_at = now
    report.reviewed_by_role = "Admin"
    report.reviewed_by_name = (
        reviewed_by_name.strip()
    )
    report.review_remarks = remarks.strip()

    incident.status = "Report Correction Required"
    incident.last_updated_by_role = "Admin"
    incident.last_updated_by_name = (
        reviewed_by_name.strip()
    )

    add_incident_history(
        db=db,
        incident=incident,
        event_type="Technician Report Returned",
        old_status=old_status,
        new_status=incident.status,
        changed_by_role="Admin",
        changed_by_name=reviewed_by_name.strip(),
        remarks=remarks.strip(),
    )

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    return get_report(
        db=db,
        report_id=report.id,
    )