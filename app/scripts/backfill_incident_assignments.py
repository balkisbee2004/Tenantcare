from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database.session import SessionLocal
from app.models.incident import Incident
from app.models.incident_assignment import IncidentAssignment
from app.services.smart_assignment_engine import select_best_technician
from app.services.assignment_service import (
    generate_assignment_number,
    get_next_assignment_sequence,
)


ASSIGNMENT_STATUS_MAP = {
    "Assigned": "Pending",
    "Pending Acceptance": "Pending",
    "Accepted": "Accepted",
    "Technician En Route": "Travel Started",
    "Technician Arrived": "Arrived",
    "In Progress": "In Progress",
    "Materials Required": "In Progress",
    "Paused": "Paused",
    "Work Paused": "Paused",
    "Report Pending": "Completed",
    "Resolved": "Completed",
    "Closed": "Completed",
    "Reopened": "Pending",
}


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def backfill_assignments(db: Session) -> tuple[int, int]:
    incidents = db.scalars(
        select(Incident)
        .options(
            joinedload(Incident.category),
            joinedload(Incident.building),
            joinedload(Incident.assignments),
        )
        .where(
            Incident.status.in_(ASSIGNMENT_STATUS_MAP.keys())
        )
        .order_by(Incident.id.asc())
    ).unique().all()

    created_count = 0
    skipped_count = 0

    for incident in incidents:
        if incident.assignments:
            print(
                f"SKIPPED {incident.ticket_number}: "
                f"assignment already exists."
            )
            skipped_count += 1
            continue

        try:
            selected = select_best_technician(
                db=db,
                incident=incident,
            )
        except ValueError as exc:
            print(
                f"SKIPPED {incident.ticket_number}: {exc}"
            )
            skipped_count += 1
            continue

        technician = selected.technician

        sequence = get_next_assignment_sequence(
            db=db,
            incident_id=incident.id,
        )

        assignment_status = ASSIGNMENT_STATUS_MAP[
            incident.status
        ]

        assigned_at = (
            incident.assigned_at
            or incident.created_at
            or utc_now()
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
            assignment_type="Seed Data Backfill",
            assignment_status=assignment_status,
            assigned_by_role="System",
            assigned_by_name="Assignment Backfill",
            assigned_at=assigned_at,
            technician_response=(
                "Accepted"
                if assignment_status != "Pending"
                else None
            ),
            responded_at=incident.accepted_at,
            travel_started_at=(
                assigned_at
                if assignment_status == "Travel Started"
                else None
            ),
            arrived_at=(
                assigned_at
                if assignment_status == "Arrived"
                else None
            ),
            work_started_at=incident.work_started_at,
            work_paused_at=incident.work_paused_at,
            work_resumed_at=incident.work_resumed_at,
            work_completed_at=incident.work_completed_at,
            remarks=(
                "Assignment record created for existing "
                "seeded incident."
            ),
        )

        db.add(assignment)
        db.flush()

        print(
            f"CREATED {incident.ticket_number} -> "
            f"{technician.technician_name} "
            f"({assignment_status})"
        )

        created_count += 1

    db.commit()

    return created_count, skipped_count


def main() -> None:
    db = SessionLocal()

    try:
        created, skipped = backfill_assignments(db)

        print("\nBackfill completed.")
        print(f"Assignments created: {created}")
        print(f"Incidents skipped: {skipped}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()