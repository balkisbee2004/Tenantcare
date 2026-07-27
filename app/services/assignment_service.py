from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.incident import Incident, IncidentHistory
from app.models.incident_assignment import IncidentAssignment
from app.models.technician import Technician

from app.services.sla_service import complete_response_sla

from app.services.notification_service import (
    notify_assignment_accepted,
    notify_assignment_created,
    notify_assignment_declined,
    notify_technician_arrived,
    notify_travel_started,
    notify_work_completed,
    notify_work_started,
)

ACTIVE_ASSIGNMENT_STATUSES = {
    "Pending",
    "Accepted",
    "Travel Started",
    "Arrived",
    "In Progress",
    "Paused",
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def generate_assignment_number(
    db: Session,
    incident_id: int,
    sequence: int,
) -> str:
    """
    Generates a readable assignment number.

    Example:
    ASN-000001-01
    """
    return f"ASN-{incident_id:06d}-{sequence:02d}"


def add_incident_history(
    db: Session,
    incident: Incident,
    event_type: str,
    changed_by_role: str,
    changed_by_name: str,
    remarks: str | None = None,
    old_status: str | None = None,
    new_status: str | None = None,
    field_name: str | None = None,
    old_value: str | None = None,
    new_value: str | None = None,
) -> IncidentHistory:
    history = IncidentHistory(
        incident_id=incident.id,
        event_type=event_type,
        old_status=old_status,
        new_status=new_status,
        field_name=field_name,
        old_value=old_value,
        new_value=new_value,
        changed_by_role=changed_by_role,
        changed_by_name=changed_by_name,
        remarks=remarks,
    )

    db.add(history)

    return history


def get_incident_or_error(
    db: Session,
    incident_id: int,
) -> Incident:
    incident = db.scalar(
        select(Incident)
        .options(
            joinedload(Incident.tenant),
            joinedload(Incident.building),
            joinedload(Incident.unit),
            joinedload(Incident.category),
            joinedload(Incident.incident_type),
        )
        .where(Incident.id == incident_id)
    )

    if incident is None:
        raise ValueError("Incident not found.")

    return incident


def get_technician_or_error(
    db: Session,
    technician_id: int,
) -> Technician:
    technician = db.scalar(
        select(Technician)
        .options(joinedload(Technician.vendor))
        .where(Technician.id == technician_id)
    )

    if technician is None:
        raise ValueError("Technician not found.")

    return technician


def validate_technician_for_assignment(
    technician: Technician,
) -> None:
    if not technician.is_active:
        raise ValueError(
            "Inactive technician cannot receive assignments."
        )

    if technician.active_status != "Active":
        raise ValueError(
            "Technician active status must be Active."
        )

    if technician.availability not in {
        "Available",
        "Busy",
    }:
        raise ValueError(
            "Technician is currently unavailable."
        )

    if technician.vendor_id is None:
        raise ValueError(
            "Technician must be linked to a vendor."
        )


def get_current_assignment(
    db: Session,
    incident_id: int,
) -> IncidentAssignment | None:
    return db.scalar(
        select(IncidentAssignment)
        .options(
            joinedload(IncidentAssignment.technician),
            joinedload(IncidentAssignment.vendor),
        )
        .where(
            IncidentAssignment.incident_id == incident_id,
            IncidentAssignment.assignment_status.in_(
                ACTIVE_ASSIGNMENT_STATUSES
            ),
        )
        .order_by(
            IncidentAssignment.assignment_sequence.desc()
        )
    )


def get_assignment_or_error(
    db: Session,
    assignment_id: int,
) -> IncidentAssignment:
    assignment = db.scalar(
        select(IncidentAssignment)
        .options(
            joinedload(IncidentAssignment.incident),
            joinedload(IncidentAssignment.technician),
            joinedload(IncidentAssignment.vendor),
        )
        .where(IncidentAssignment.id == assignment_id)
    )

    if assignment is None:
        raise ValueError("Incident assignment not found.")

    return assignment


def get_next_assignment_sequence(
    db: Session,
    incident_id: int,
) -> int:
    latest_assignment = db.scalar(
        select(IncidentAssignment)
        .where(
            IncidentAssignment.incident_id == incident_id
        )
        .order_by(
            IncidentAssignment.assignment_sequence.desc()
        )
    )

    if latest_assignment is None:
        return 1

    return latest_assignment.assignment_sequence + 1


def assign_incident(
    db: Session,
    incident_id: int,
    technician_id: int,
    assigned_by_role: str,
    assigned_by_name: str,
    assignment_type: str = "Automatic",
    remarks: str | None = None,
) -> IncidentAssignment:
    incident = get_incident_or_error(
        db=db,
        incident_id=incident_id,
    )

    technician = get_technician_or_error(
        db=db,
        technician_id=technician_id,
    )

    validate_technician_for_assignment(technician)

    existing_assignment = get_current_assignment(
        db=db,
        incident_id=incident_id,
    )

    if existing_assignment is not None:
        raise ValueError(
            "Incident already has an active assignment."
        )

    sequence = get_next_assignment_sequence(
        db=db,
        incident_id=incident_id,
    )

    assignment = IncidentAssignment(
        assignment_number=generate_assignment_number(
            db=db,
            incident_id=incident.id,
            sequence=sequence,
        ),
        incident_id=incident.id,
        assignment_sequence=sequence,
        vendor_id=technician.vendor_id,
        technician_id=technician.id,
        assignment_type=assignment_type,
        assignment_status="Pending",
        assigned_by_role=assigned_by_role.strip(),
        assigned_by_name=assigned_by_name.strip(),
        assigned_at=utc_now(),
        remarks=remarks,
    )

    old_status = incident.status

    incident.status = "Pending Acceptance"
    incident.assigned_at = utc_now()
    incident.last_updated_by_role = assigned_by_role
    incident.last_updated_by_name = assigned_by_name

    if sequence > 1:
        incident.reassigned_at = utc_now()

    technician.availability = "Busy"

    db.add(assignment)
    db.flush()

    add_incident_history(
        db=db,
        incident=incident,
        event_type=(
            "Incident Reassigned"
            if sequence > 1
            else "Incident Assigned"
        ),
        old_status=old_status,
        new_status=incident.status,
        changed_by_role=assigned_by_role,
        changed_by_name=assigned_by_name,
        remarks=(
            remarks
            or (
                f"Assigned to technician "
                f"{technician.technician_name}."
            )
        ),
    )

    notify_assignment_created(
        db=db,
        incident=incident,
        technician=technician,
    )

    db.commit()
    db.refresh(assignment)

    return assignment


def technician_accept_assignment(
    db: Session,
    assignment_id: int,
    technician_id: int,
    remarks: str | None = None,
) -> IncidentAssignment:
    assignment = get_assignment_or_error(
        db=db,
        assignment_id=assignment_id,
    )

    if assignment.technician_id != technician_id:
        raise ValueError(
            "This assignment does not belong to the technician."
        )

    if assignment.assignment_status != "Pending":
        raise ValueError(
            "Only pending assignments can be accepted."
        )

    incident = assignment.incident
    technician = assignment.technician
    validate_technician_for_assignment(
        technician=technician,
    )
    now = utc_now()

    old_status = incident.status

    assignment.assignment_status = "Accepted"
    assignment.technician_response = "Accepted"
    assignment.responded_at = now
    assignment.remarks = remarks

    incident.status = "Accepted"
    incident.accepted_at = now
    incident.last_updated_by_role = "Technician"
    incident.last_updated_by_name = (
        technician.technician_name
    )

    technician.availability = "Busy"

    complete_response_sla(
        db=db,
        incident=incident,
        completed_at=now,
        changed_by_name=technician.technician_name,
    )

    add_incident_history(
        db=db,
        incident=incident,
        event_type="Assignment Accepted",
        old_status=old_status,
        new_status=incident.status,
        changed_by_role="Technician",
        changed_by_name=technician.technician_name,
        remarks=(
            remarks
            or "Technician accepted the assignment."
        ),
    )
    notify_assignment_accepted(
        db=db,
        incident=incident,
        technician=technician,
    )
    db.commit()
    db.refresh(assignment)

    return assignment


def find_replacement_technician(
    db: Session,
    declined_technician: Technician,
) -> Technician | None:
    """
    Temporary fallback reassignment logic.

    Finds another active and available technician from the
    same vendor and department.

    Later this can be replaced by the complete service-mapping
    and technician-effectiveness assignment engine.
    """
    return db.scalar(
        select(Technician)
        .where(
            Technician.id != declined_technician.id,
            Technician.vendor_id
            == declined_technician.vendor_id,
            Technician.department
            == declined_technician.department,
            Technician.is_active.is_(True),
            Technician.active_status == "Active",
            Technician.availability == "Available",
        )
        .order_by(Technician.id.asc())
    )


def technician_decline_assignment(
    db: Session,
    assignment_id: int,
    technician_id: int,
    decline_reason: str,
) -> tuple[IncidentAssignment, IncidentAssignment | None]:
    cleaned_reason = decline_reason.strip()

    if not cleaned_reason:
        raise ValueError(
            "Decline reason is required."
        )

    assignment = get_assignment_or_error(
        db=db,
        assignment_id=assignment_id,
    )

    if assignment.technician_id != technician_id:
        raise ValueError(
            "This assignment does not belong to the technician."
        )

    if assignment.assignment_status != "Pending":
        raise ValueError(
            "Only pending assignments can be declined."
        )

    incident = assignment.incident
    technician = assignment.technician
    now = utc_now()

    old_status = incident.status

    assignment.assignment_status = "Declined"
    assignment.technician_response = "Declined"
    assignment.responded_at = now
    assignment.decline_reason = cleaned_reason

    incident.status = "Awaiting Assignment"
    incident.declined_at = now
    incident.last_updated_by_role = "Technician"
    incident.last_updated_by_name = (
        technician.technician_name
    )

    technician.availability = "Available"

    add_incident_history(
        db=db,
        incident=incident,
        event_type="Assignment Declined",
        old_status=old_status,
        new_status=incident.status,
        changed_by_role="Technician",
        changed_by_name=technician.technician_name,
        remarks=cleaned_reason,
    )

    replacement = find_replacement_technician(
        db=db,
        declined_technician=technician,
    )

    new_assignment = None

    if replacement is not None:
        sequence = get_next_assignment_sequence(
            db=db,
            incident_id=incident.id,
        )

        new_assignment = IncidentAssignment(
            assignment_number=generate_assignment_number(
                db=db,
                incident_id=incident.id,
                sequence=sequence,
            ),
            incident_id=incident.id,
            assignment_sequence=sequence,
            vendor_id=replacement.vendor_id,
            technician_id=replacement.id,
            assignment_type="Automatic Reassignment",
            assignment_status="Pending",
            assigned_by_role="System",
            assigned_by_name="Assignment Engine",
            assigned_at=now,
            remarks=(
                "Automatically reassigned after technician "
                "declined the previous assignment."
            ),
        )

        incident.status = "Pending Acceptance"
        incident.reassigned_at = now
        incident.last_updated_by_role = "System"
        incident.last_updated_by_name = (
            "Assignment Engine"
        )

        replacement.availability = "Busy"

        db.add(new_assignment)
        db.flush()

        add_incident_history(
            db=db,
            incident=incident,
            event_type="Incident Automatically Reassigned",
            old_status="Awaiting Assignment",
            new_status="Pending Acceptance",
            changed_by_role="System",
            changed_by_name="Assignment Engine",
            remarks=(
                f"Reassigned to "
                f"{replacement.technician_name}."
            ),
        )

        notify_assignment_created(
            db=db,
            incident=incident,
            technician=replacement,
        )

    else:
        add_incident_history(
            db=db,
            incident=incident,
            event_type="Automatic Reassignment Failed",
            old_status="Awaiting Assignment",
            new_status="Awaiting Assignment",
            changed_by_role="System",
            changed_by_name="Assignment Engine",
            remarks=(
                "No alternative active and available "
                "technician was found."
            ),
        )
    notify_assignment_declined(
        db=db,
        incident=incident,
        technician=technician,
        reason=cleaned_reason,
    )
    db.commit()
    db.refresh(assignment)

    if new_assignment is not None:
        db.refresh(new_assignment)

    return assignment, new_assignment


def start_travel(
    db: Session,
    assignment_id: int,
    technician_id: int,
) -> IncidentAssignment:
    assignment = get_assignment_or_error(
        db=db,
        assignment_id=assignment_id,
    )

    if assignment.technician_id != technician_id:
        raise ValueError(
            "This assignment does not belong to the technician."
        )

    if assignment.assignment_status != "Accepted":
        raise ValueError(
            "Assignment must be accepted before travel starts."
        )

    incident = assignment.incident
    technician = assignment.technician
    now = utc_now()

    old_status = incident.status

    assignment.assignment_status = "Travel Started"
    assignment.travel_started_at = now

    incident.status = "Technician En Route"
    incident.last_updated_by_role = "Technician"
    incident.last_updated_by_name = (
        technician.technician_name
    )

    add_incident_history(
        db=db,
        incident=incident,
        event_type="Technician Travel Started",
        old_status=old_status,
        new_status=incident.status,
        changed_by_role="Technician",
        changed_by_name=technician.technician_name,
        remarks="Technician started travelling to the location.",
    )
    notify_travel_started(
        db=db,
        incident=incident,
        technician=technician,
    )
    db.commit()
    db.refresh(assignment)

    return assignment


def mark_arrived(
    db: Session,
    assignment_id: int,
    technician_id: int,
) -> IncidentAssignment:
    assignment = get_assignment_or_error(
        db=db,
        assignment_id=assignment_id,
    )

    if assignment.technician_id != technician_id:
        raise ValueError(
            "This assignment does not belong to the technician."
        )

    if assignment.assignment_status not in {
        "Accepted",
        "Travel Started",
    }:
        raise ValueError(
            "Assignment must be accepted before marking arrival."
        )

    incident = assignment.incident
    technician = assignment.technician
    now = utc_now()

    old_status = incident.status

    assignment.assignment_status = "Arrived"
    assignment.arrived_at = now

    incident.status = "Technician Arrived"
    incident.last_updated_by_role = "Technician"
    incident.last_updated_by_name = (
        technician.technician_name
    )

    add_incident_history(
        db=db,
        incident=incident,
        event_type="Technician Arrived",
        old_status=old_status,
        new_status=incident.status,
        changed_by_role="Technician",
        changed_by_name=technician.technician_name,
        remarks="Technician arrived at the incident location.",
    )
    notify_technician_arrived(
        db=db,
        incident=incident,
        technician=technician,
    )
    db.commit()
    db.refresh(assignment)

    return assignment


def start_work(
    db: Session,
    assignment_id: int,
    technician_id: int,
) -> IncidentAssignment:
    assignment = get_assignment_or_error(
        db=db,
        assignment_id=assignment_id,
    )

    if assignment.technician_id != technician_id:
        raise ValueError(
            "This assignment does not belong to the technician."
        )

    if assignment.assignment_status not in {
        "Accepted",
        "Travel Started",
        "Arrived",
    }:
        raise ValueError(
            "Assignment cannot be started from its current status."
        )

    incident = assignment.incident
    technician = assignment.technician
    now = utc_now()

    old_status = incident.status

    assignment.assignment_status = "In Progress"
    assignment.work_started_at = now

    incident.status = "In Progress"
    incident.work_started_at = now
    incident.last_updated_by_role = "Technician"
    incident.last_updated_by_name = (
        technician.technician_name
    )

    add_incident_history(
        db=db,
        incident=incident,
        event_type="Work Started",
        old_status=old_status,
        new_status=incident.status,
        changed_by_role="Technician",
        changed_by_name=technician.technician_name,
        remarks="Technician started working on the incident.",
    )
    notify_work_started(
        db=db,
        incident=incident,
        technician=technician,
    )
    db.commit()
    db.refresh(assignment)

    return assignment


def pause_work(
    db: Session,
    assignment_id: int,
    technician_id: int,
    remarks: str,
) -> IncidentAssignment:
    cleaned_remarks = remarks.strip()

    if not cleaned_remarks:
        raise ValueError(
            "Pause reason is required."
        )

    assignment = get_assignment_or_error(
        db=db,
        assignment_id=assignment_id,
    )

    if assignment.technician_id != technician_id:
        raise ValueError(
            "This assignment does not belong to the technician."
        )

    if assignment.assignment_status != "In Progress":
        raise ValueError(
            "Only work in progress can be paused."
        )

    incident = assignment.incident
    technician = assignment.technician
    now = utc_now()

    old_status = incident.status

    assignment.assignment_status = "Paused"
    assignment.work_paused_at = now
    assignment.remarks = cleaned_remarks

    incident.status = "Work Paused"
    incident.work_paused_at = now
    incident.last_updated_by_role = "Technician"
    incident.last_updated_by_name = (
        technician.technician_name
    )

    add_incident_history(
        db=db,
        incident=incident,
        event_type="Work Paused",
        old_status=old_status,
        new_status=incident.status,
        changed_by_role="Technician",
        changed_by_name=technician.technician_name,
        remarks=cleaned_remarks,
    )

    db.commit()
    db.refresh(assignment)

    return assignment


def resume_work(
    db: Session,
    assignment_id: int,
    technician_id: int,
) -> IncidentAssignment:
    assignment = get_assignment_or_error(
        db=db,
        assignment_id=assignment_id,
    )

    if assignment.technician_id != technician_id:
        raise ValueError(
            "This assignment does not belong to the technician."
        )

    if assignment.assignment_status != "Paused":
        raise ValueError(
            "Only paused work can be resumed."
        )

    incident = assignment.incident
    technician = assignment.technician
    now = utc_now()

    old_status = incident.status

    assignment.assignment_status = "In Progress"
    assignment.work_resumed_at = now

    incident.status = "In Progress"
    incident.work_resumed_at = now
    incident.last_updated_by_role = "Technician"
    incident.last_updated_by_name = (
        technician.technician_name
    )

    add_incident_history(
        db=db,
        incident=incident,
        event_type="Work Resumed",
        old_status=old_status,
        new_status=incident.status,
        changed_by_role="Technician",
        changed_by_name=technician.technician_name,
        remarks="Technician resumed work.",
    )

    db.commit()
    db.refresh(assignment)

    return assignment


def mark_work_completed(
    db: Session,
    assignment_id: int,
    technician_id: int,
    remarks: str | None = None,
) -> IncidentAssignment:
    assignment = get_assignment_or_error(
        db=db,
        assignment_id=assignment_id,
    )

    if assignment.technician_id != technician_id:
        raise ValueError(
            "This assignment does not belong to the technician."
        )

    if assignment.assignment_status != "In Progress":
        raise ValueError(
            "Only work in progress can be completed."
        )

    incident = assignment.incident
    technician = assignment.technician
    now = utc_now()

    old_status = incident.status

    assignment.assignment_status = "Completed"
    assignment.work_completed_at = now
    assignment.remarks = remarks

    incident.status = "Report Pending"
    incident.work_completed_at = now
    incident.last_updated_by_role = "Technician"
    incident.last_updated_by_name = (
        technician.technician_name
    )

    add_incident_history(
        db=db,
        incident=incident,
        event_type="Work Completed",
        old_status=old_status,
        new_status=incident.status,
        changed_by_role="Technician",
        changed_by_name=technician.technician_name,
        remarks=(
            remarks
            or "Technician completed the maintenance work."
        ),
    )
    notify_work_completed(
        db=db,
        incident=incident,
        technician=technician,
    )
    db.commit()
    db.refresh(assignment)

    return assignment