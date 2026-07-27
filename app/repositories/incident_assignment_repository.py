from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.incident_assignment import IncidentAssignment
from app.services.assignment_service import assign_incident
from app.services.smart_assignment_engine import (
    get_incident_for_assignment,
    select_best_technician,
)


ACTIVE_ASSIGNMENT_STATUSES = {
    "Pending",
    "Accepted",
    "Travel Started",
    "Arrived",
    "In Progress",
    "Paused",
}


def _load_options():
    return (
        joinedload(IncidentAssignment.vendor),
        joinedload(IncidentAssignment.technician),
    )


def get_assignment(
    db: Session,
    assignment_id: int,
) -> IncidentAssignment | None:
    return db.scalar(
        select(IncidentAssignment)
        .options(*_load_options())
        .where(IncidentAssignment.id == assignment_id)
    )


def get_assignment_by_number(
    db: Session,
    assignment_number: str,
) -> IncidentAssignment | None:
    return db.scalar(
        select(IncidentAssignment)
        .options(*_load_options())
        .where(
            IncidentAssignment.assignment_number
            == assignment_number.strip().upper()
        )
    )


def get_assignments(
    db: Session,
    incident_id: int | None = None,
    vendor_id: int | None = None,
    technician_id: int | None = None,
    assignment_status: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[IncidentAssignment]:
    query = (
        select(IncidentAssignment)
        .options(*_load_options())
        .order_by(
            IncidentAssignment.created_at.desc(),
            IncidentAssignment.id.desc(),
        )
    )

    if incident_id is not None:
        query = query.where(IncidentAssignment.incident_id == incident_id)
    if vendor_id is not None:
        query = query.where(IncidentAssignment.vendor_id == vendor_id)
    if technician_id is not None:
        query = query.where(IncidentAssignment.technician_id == technician_id)
    if assignment_status:
        query = query.where(
            IncidentAssignment.assignment_status == assignment_status.strip()
        )

    return list(db.scalars(query.offset(skip).limit(limit)).unique().all())


def get_incident_assignments(
    db: Session,
    incident_id: int,
) -> list[IncidentAssignment]:
    return list(
        db.scalars(
            select(IncidentAssignment)
            .options(*_load_options())
            .where(IncidentAssignment.incident_id == incident_id)
            .order_by(IncidentAssignment.assignment_sequence.asc())
        ).unique().all()
    )


def has_active_assignment(db: Session, incident_id: int) -> bool:
    assignment_id = db.scalar(
        select(IncidentAssignment.id)
        .where(
            IncidentAssignment.incident_id == incident_id,
            IncidentAssignment.assignment_status.in_(
                ACTIVE_ASSIGNMENT_STATUSES
            ),
        )
        .limit(1)
    )
    return assignment_id is not None


def automatically_assign_incident(
    db: Session,
    incident_id: int,
) -> IncidentAssignment:
    incident = get_incident_for_assignment(db=db, incident_id=incident_id)

    if has_active_assignment(db=db, incident_id=incident.id):
        raise ValueError("Incident already has an active assignment.")

    selected = select_best_technician(db=db, incident=incident)

    remarks = (
        f"Smart assignment score {selected.total_score:.2f}; "
        f"active jobs: {selected.active_job_count}; "
        f"mapping: {selected.service_mapping.mapping_code}."
    )

    return assign_incident(
        db=db,
        incident_id=incident.id,
        technician_id=selected.technician.id,
        assigned_by_role="System",
        assigned_by_name="Smart Assignment Engine",
        assignment_type="Automatic",
        remarks=remarks,
    )
