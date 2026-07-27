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
from app.repositories.incident_assignment_repository import (
    automatically_assign_incident,
    get_assignment,
    get_assignment_by_number,
    get_assignments,
    get_incident_assignments,
)
from app.schemas.incident_assignment import (
    AssignmentAcceptRequest,
    AssignmentCompleteRequest,
    AssignmentDeclineRequest,
    AssignmentDeclineResponse,
    AssignmentPauseRequest,
    AssignmentTechnicianRequest,
    IncidentAssignmentResponse,
)
from app.services.assignment_service import (
    mark_arrived,
    mark_work_completed,
    pause_work,
    resume_work,
    start_travel,
    start_work,
    technician_accept_assignment,
    technician_decline_assignment,
)


router = APIRouter(
    prefix="/api/incident-assignments",
    tags=["Incident Assignment"],
)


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
    "/auto-assign/{incident_id}",
    response_model=IncidentAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def auto_assign_incident(
    incident_id: int,
    db: Session = Depends(get_db),
):
    try:
        return automatically_assign_incident(
            db=db,
            incident_id=incident_id,
        )

    except ValueError as error:
        raise_workflow_error(error)

    except SQLAlchemyError as error:
        raise_database_error(
            db=db,
            error=error,
            message="Unable to assign incident.",
        )


@router.get(
    "",
    response_model=list[IncidentAssignmentResponse],
)
def list_assignments(
    incident_id: int | None = Query(
        default=None,
        gt=0,
    ),
    vendor_id: int | None = Query(
        default=None,
        gt=0,
    ),
    technician_id: int | None = Query(
        default=None,
        gt=0,
    ),
    assignment_status: str | None = Query(
        default=None,
        max_length=30,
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
    return get_assignments(
        db=db,
        incident_id=incident_id,
        vendor_id=vendor_id,
        technician_id=technician_id,
        assignment_status=assignment_status,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/number/{assignment_number}",
    response_model=IncidentAssignmentResponse,
)
def view_assignment_by_number(
    assignment_number: str,
    db: Session = Depends(get_db),
):
    assignment = get_assignment_by_number(
        db=db,
        assignment_number=assignment_number,
    )

    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident assignment not found.",
        )

    return assignment


@router.get(
    "/incident/{incident_id}",
    response_model=list[IncidentAssignmentResponse],
)
def view_incident_assignments(
    incident_id: int,
    db: Session = Depends(get_db),
):
    return get_incident_assignments(
        db=db,
        incident_id=incident_id,
    )


@router.get(
    "/technician/{technician_id}",
    response_model=list[IncidentAssignmentResponse],
)
def view_technician_assignments(
    technician_id: int,
    assignment_status: str | None = Query(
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
    return get_assignments(
        db=db,
        incident_id=None,
        vendor_id=None,
        technician_id=technician_id,
        assignment_status=assignment_status,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/vendor/{vendor_id}",
    response_model=list[IncidentAssignmentResponse],
)
def view_vendor_assignments(
    vendor_id: int,
    assignment_status: str | None = Query(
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
    return get_assignments(
        db=db,
        incident_id=None,
        vendor_id=vendor_id,
        technician_id=None,
        assignment_status=assignment_status,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{assignment_id}",
    response_model=IncidentAssignmentResponse,
)
def view_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
):
    assignment = get_assignment(
        db=db,
        assignment_id=assignment_id,
    )

    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident assignment not found.",
        )

    return assignment


@router.post(
    "/{assignment_id}/accept",
    response_model=IncidentAssignmentResponse,
)
def accept_incident_assignment(
    assignment_id: int,
    data: AssignmentAcceptRequest,
    db: Session = Depends(get_db),
):
    try:
        return technician_accept_assignment(
            db=db,
            assignment_id=assignment_id,
            technician_id=data.technician_id,
            remarks=data.remarks,
        )

    except ValueError as error:
        raise_workflow_error(error)

    except SQLAlchemyError as error:
        raise_database_error(
            db=db,
            error=error,
            message="Unable to accept assignment.",
        )


@router.post(
    "/{assignment_id}/decline",
    response_model=AssignmentDeclineResponse,
)
def decline_incident_assignment(
    assignment_id: int,
    data: AssignmentDeclineRequest,
    db: Session = Depends(get_db),
):
    try:
        (
            declined_assignment,
            reassigned_assignment,
        ) = technician_decline_assignment(
            db=db,
            assignment_id=assignment_id,
            technician_id=data.technician_id,
            decline_reason=data.decline_reason,
        )

        return AssignmentDeclineResponse(
            declined_assignment=declined_assignment,
            reassigned=(
                reassigned_assignment is not None
            ),
            reassigned_assignment=reassigned_assignment,
            message=(
                "Assignment declined and automatically "
                "reassigned."
                if reassigned_assignment is not None
                else (
                    "Assignment declined. No alternative "
                    "technician is currently available."
                )
            ),
        )

    except ValueError as error:
        raise_workflow_error(error)

    except SQLAlchemyError as error:
        raise_database_error(
            db=db,
            error=error,
            message="Unable to decline assignment.",
        )


@router.post(
    "/{assignment_id}/start-travel",
    response_model=IncidentAssignmentResponse,
)
def technician_start_travel(
    assignment_id: int,
    data: AssignmentTechnicianRequest,
    db: Session = Depends(get_db),
):
    try:
        return start_travel(
            db=db,
            assignment_id=assignment_id,
            technician_id=data.technician_id,
        )

    except ValueError as error:
        raise_workflow_error(error)

    except SQLAlchemyError as error:
        raise_database_error(
            db=db,
            error=error,
            message="Unable to start technician travel.",
        )


@router.post(
    "/{assignment_id}/arrive",
    response_model=IncidentAssignmentResponse,
)
def technician_arrived(
    assignment_id: int,
    data: AssignmentTechnicianRequest,
    db: Session = Depends(get_db),
):
    try:
        return mark_arrived(
            db=db,
            assignment_id=assignment_id,
            technician_id=data.technician_id,
        )

    except ValueError as error:
        raise_workflow_error(error)

    except SQLAlchemyError as error:
        raise_database_error(
            db=db,
            error=error,
            message="Unable to mark technician arrival.",
        )


@router.post(
    "/{assignment_id}/start-work",
    response_model=IncidentAssignmentResponse,
)
def technician_start_work(
    assignment_id: int,
    data: AssignmentTechnicianRequest,
    db: Session = Depends(get_db),
):
    try:
        return start_work(
            db=db,
            assignment_id=assignment_id,
            technician_id=data.technician_id,
        )

    except ValueError as error:
        raise_workflow_error(error)

    except SQLAlchemyError as error:
        raise_database_error(
            db=db,
            error=error,
            message="Unable to start work.",
        )


@router.post(
    "/{assignment_id}/pause-work",
    response_model=IncidentAssignmentResponse,
)
def technician_pause_work(
    assignment_id: int,
    data: AssignmentPauseRequest,
    db: Session = Depends(get_db),
):
    try:
        return pause_work(
            db=db,
            assignment_id=assignment_id,
            technician_id=data.technician_id,
            remarks=data.reason,
        )

    except ValueError as error:
        raise_workflow_error(error)

    except SQLAlchemyError as error:
        raise_database_error(
            db=db,
            error=error,
            message="Unable to pause work.",
        )


@router.post(
    "/{assignment_id}/resume-work",
    response_model=IncidentAssignmentResponse,
)
def technician_resume_work(
    assignment_id: int,
    data: AssignmentTechnicianRequest,
    db: Session = Depends(get_db),
):
    try:
        return resume_work(
            db=db,
            assignment_id=assignment_id,
            technician_id=data.technician_id,
        )

    except ValueError as error:
        raise_workflow_error(error)

    except SQLAlchemyError as error:
        raise_database_error(
            db=db,
            error=error,
            message="Unable to resume work.",
        )


@router.post(
    "/{assignment_id}/complete-work",
    response_model=IncidentAssignmentResponse,
)
def technician_complete_work(
    assignment_id: int,
    data: AssignmentCompleteRequest,
    db: Session = Depends(get_db),
):
    try:
        return mark_work_completed(
            db=db,
            assignment_id=assignment_id,
            technician_id=data.technician_id,
            remarks=data.remarks,
        )

    except ValueError as error:
        raise_workflow_error(error)

    except SQLAlchemyError as error:
        raise_database_error(
            db=db,
            error=error,
            message="Unable to complete work.",
        )