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
from app.repositories.incident_attachment_repository import (
    create_incident_attachment,
    delete_incident_attachment,
    get_attachment,
    get_incident_attachments,
    update_incident_attachment,
)
from app.schemas.incident_attachment import (
    IncidentAttachmentResponse,
    IncidentAttachmentUpdate,
)


router = APIRouter(
    prefix="/api/incident-attachments",
    tags=["Incident Attachments"],
)

BASE_DIR = Path(__file__).resolve().parents[2]


def raise_workflow_error(
    error: ValueError,
) -> None:
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=str(error),
    ) from error


def raise_database_error(
    db: Session,
    error: SQLAlchemyError,
    message: str,
) -> None:
    db.rollback()

    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=message,
    ) from error


@router.post(
    "/incident/{incident_id}",
    response_model=IncidentAttachmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_incident_attachment(
    incident_id: int,
    attachment_type: str = Form(
        default="Issue Photo",
    ),
    caption: str | None = Form(
        default=None,
    ),
    uploaded_by_role: str = Form(
        default="Tenant",
    ),
    uploaded_by_name: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    try:
        return await create_incident_attachment(
            db=db,
            incident_id=incident_id,
            attachment_type=attachment_type,
            caption=caption,
            uploaded_by_role=uploaded_by_role,
            uploaded_by_name=uploaded_by_name,
            upload_file=file,
            base_directory=BASE_DIR,
        )

    except ValueError as error:
        raise_workflow_error(error)

    except SQLAlchemyError as error:
        raise_database_error(
            db=db,
            error=error,
            message="Unable to upload incident attachment.",
        )


@router.get(
    "/incident/{incident_id}",
    response_model=list[IncidentAttachmentResponse],
)
def list_incident_attachments(
    incident_id: int,
    db: Session = Depends(get_db),
):
    return get_incident_attachments(
        db=db,
        incident_id=incident_id,
    )


@router.get(
    "/{attachment_id}",
    response_model=IncidentAttachmentResponse,
)
def view_incident_attachment(
    attachment_id: int,
    db: Session = Depends(get_db),
):
    attachment = get_attachment(
        db=db,
        attachment_id=attachment_id,
    )

    if attachment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident attachment not found.",
        )

    return attachment


@router.put(
    "/{attachment_id}",
    response_model=IncidentAttachmentResponse,
)
def edit_incident_attachment(
    attachment_id: int,
    data: IncidentAttachmentUpdate,
    changed_by_role: str = Query(
        default="Admin",
        min_length=2,
        max_length=30,
    ),
    changed_by_name: str = Query(
        min_length=2,
        max_length=150,
    ),
    db: Session = Depends(get_db),
):
    attachment = get_attachment(
        db=db,
        attachment_id=attachment_id,
    )

    if attachment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident attachment not found.",
        )

    try:
        return update_incident_attachment(
            db=db,
            attachment=attachment,
            data=data,
            changed_by_role=changed_by_role,
            changed_by_name=changed_by_name,
        )

    except ValueError as error:
        raise_workflow_error(error)

    except SQLAlchemyError as error:
        raise_database_error(
            db=db,
            error=error,
            message="Unable to update incident attachment.",
        )


@router.delete(
    "/{attachment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_incident_attachment(
    attachment_id: int,
    changed_by_role: str = Query(
        default="Admin",
        min_length=2,
        max_length=30,
    ),
    changed_by_name: str = Query(
        min_length=2,
        max_length=150,
    ),
    db: Session = Depends(get_db),
):
    attachment = get_attachment(
        db=db,
        attachment_id=attachment_id,
    )

    if attachment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident attachment not found.",
        )

    try:
        delete_incident_attachment(
            db=db,
            attachment=attachment,
            changed_by_role=changed_by_role,
            changed_by_name=changed_by_name,
            base_directory=BASE_DIR,
        )

    except SQLAlchemyError as error:
        raise_database_error(
            db=db,
            error=error,
            message="Unable to delete incident attachment.",
        )

    return None