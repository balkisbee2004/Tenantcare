from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.incident import (
    Incident,
    IncidentHistory,
)
from app.models.incident_attachment import IncidentAttachment
from app.schemas.incident_attachment import IncidentAttachmentUpdate


ALLOWED_CONTENT_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
    "application/pdf",
}

ALLOWED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".pdf",
}

MAX_FILE_SIZE = 10 * 1024 * 1024


def get_attachment(
    db: Session,
    attachment_id: int,
) -> IncidentAttachment | None:
    query = (
        select(IncidentAttachment)
        .options(
            joinedload(IncidentAttachment.incident)
        )
        .where(
            IncidentAttachment.id == attachment_id
        )
    )

    return db.execute(
        query
    ).scalar_one_or_none()


def get_incident_attachments(
    db: Session,
    incident_id: int,
) -> list[IncidentAttachment]:
    query = (
        select(IncidentAttachment)
        .where(
            IncidentAttachment.incident_id == incident_id
        )
        .order_by(
            IncidentAttachment.uploaded_at.asc()
        )
    )

    return list(
        db.execute(query)
        .scalars()
        .all()
    )


def get_incident_or_error(
    db: Session,
    incident_id: int,
) -> Incident:
    incident = db.scalar(
        select(Incident)
        .where(
            Incident.id == incident_id
        )
    )

    if incident is None:
        raise ValueError(
            "Incident not found."
        )

    return incident


def validate_attachment_type(
    attachment_type: str,
) -> str:
    cleaned_type = attachment_type.strip()

    allowed_types = {
        "Issue Photo",
        "Supporting Document",
        "Other",
    }

    if cleaned_type not in allowed_types:
        raise ValueError(
            "Invalid attachment type."
        )

    return cleaned_type


async def create_incident_attachment(
    db: Session,
    incident_id: int,
    attachment_type: str,
    caption: str | None,
    uploaded_by_role: str,
    uploaded_by_name: str,
    upload_file: UploadFile,
    base_directory: Path,
) -> IncidentAttachment:
    incident = get_incident_or_error(
        db=db,
        incident_id=incident_id,
    )

    cleaned_attachment_type = validate_attachment_type(
        attachment_type
    )

    cleaned_role = uploaded_by_role.strip()
    cleaned_name = uploaded_by_name.strip()

    if not cleaned_role:
        raise ValueError(
            "Uploader role is required."
        )

    if not cleaned_name:
        raise ValueError(
            "Uploader name is required."
        )

    if upload_file.content_type not in ALLOWED_CONTENT_TYPES:
        raise ValueError(
            "Only JPEG, PNG, WEBP and PDF files are allowed."
        )

    file_content = await upload_file.read()

    if not file_content:
        raise ValueError(
            "Uploaded file is empty."
        )

    if len(file_content) > MAX_FILE_SIZE:
        raise ValueError(
            "File size cannot exceed 10 MB."
        )

    original_filename = (
        upload_file.filename
        or "attachment"
    )

    extension = Path(
        original_filename
    ).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(
            "Unsupported file extension."
        )

    incident_directory = (
        base_directory
        / "app"
        / "static"
        / "uploads"
        / "incidents"
        / incident.ticket_number
    )

    incident_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    stored_filename = (
        f"{uuid4().hex}{extension}"
    )

    destination = (
        incident_directory
        / stored_filename
    )

    destination.write_bytes(
        file_content
    )

    relative_path = (
        f"/static/uploads/incidents/"
        f"{incident.ticket_number}/"
        f"{stored_filename}"
    )

    attachment = IncidentAttachment(
        incident_id=incident.id,
        attachment_type=cleaned_attachment_type,
        original_filename=original_filename,
        stored_filename=stored_filename,
        file_path=relative_path,
        content_type=upload_file.content_type,
        file_size=len(file_content),
        caption=(
            caption.strip()
            if caption and caption.strip()
            else None
        ),
        uploaded_by_role=cleaned_role,
        uploaded_by_name=cleaned_name,
    )

    history = IncidentHistory(
        incident_id=incident.id,
        event_type="Incident Attachment Uploaded",
        old_status=incident.status,
        new_status=incident.status,
        field_name="attachment",
        old_value=None,
        new_value=original_filename,
        changed_by_role=cleaned_role,
        changed_by_name=cleaned_name,
        remarks=(
            f"{cleaned_attachment_type} uploaded: "
            f"{original_filename}."
        ),
    )

    try:
        db.add(attachment)
        db.add(history)
        db.commit()
        db.refresh(attachment)

    except Exception:
        db.rollback()

        if destination.exists():
            destination.unlink()

        raise

    return attachment


def update_incident_attachment(
    db: Session,
    attachment: IncidentAttachment,
    data: IncidentAttachmentUpdate,
    changed_by_role: str,
    changed_by_name: str,
) -> IncidentAttachment:
    update_data = data.model_dump(
        exclude_unset=True,
    )

    if not update_data:
        return attachment

    old_attachment_type = attachment.attachment_type
    old_caption = attachment.caption

    if "attachment_type" in update_data:
        attachment.attachment_type = validate_attachment_type(
            update_data["attachment_type"]
        )

    if "caption" in update_data:
        attachment.caption = update_data["caption"]

    history = IncidentHistory(
        incident_id=attachment.incident_id,
        event_type="Incident Attachment Updated",
        old_status=attachment.incident.status,
        new_status=attachment.incident.status,
        field_name="attachment_metadata",
        old_value=(
            f"type={old_attachment_type}; "
            f"caption={old_caption}"
        ),
        new_value=(
            f"type={attachment.attachment_type}; "
            f"caption={attachment.caption}"
        ),
        changed_by_role=changed_by_role.strip(),
        changed_by_name=changed_by_name.strip(),
        remarks=(
            f"Attachment "
            f"{attachment.original_filename} updated."
        ),
    )

    try:
        db.add(history)
        db.commit()
        db.refresh(attachment)

    except Exception:
        db.rollback()
        raise

    return attachment


def delete_incident_attachment(
    db: Session,
    attachment: IncidentAttachment,
    changed_by_role: str,
    changed_by_name: str,
    base_directory: Path,
) -> None:
    physical_path = (
        base_directory
        / attachment.file_path.lstrip("/")
    )

    history = IncidentHistory(
        incident_id=attachment.incident_id,
        event_type="Incident Attachment Deleted",
        old_status=attachment.incident.status,
        new_status=attachment.incident.status,
        field_name="attachment",
        old_value=attachment.original_filename,
        new_value=None,
        changed_by_role=changed_by_role.strip(),
        changed_by_name=changed_by_name.strip(),
        remarks=(
            f"Attachment "
            f"{attachment.original_filename} deleted."
        ),
    )

    try:
        db.add(history)
        db.delete(attachment)
        db.commit()

    except Exception:
        db.rollback()
        raise

    if physical_path.exists():
        physical_path.unlink()