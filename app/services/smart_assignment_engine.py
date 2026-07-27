from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session, joinedload

from app.models.incident import Incident
from app.models.incident_assignment import IncidentAssignment
from app.models.service_mapping import ServiceMapping
from app.models.technician import Technician

from sqlalchemy import or_
ACTIVE_ASSIGNMENT_STATUSES = {
    "Pending",
    "Accepted",
    "Travel Started",
    "Arrived",
    "In Progress",
    "Paused",
}


@dataclass(frozen=True, slots=True)
class TechnicianScore:
    technician: Technician
    service_mapping: ServiceMapping
    active_job_count: int
    total_job_count: int
    completed_job_count: int
    declined_job_count: int
    workload_score: float
    availability_score: float
    vendor_match_score: float
    building_match_score: float
    department_match_score: float
    completion_score: float
    acceptance_score: float
    experience_score: float
    total_score: float


def _percentage(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 100.0
    return round((numerator / denominator) * 100, 2)


def _normalise(value: str | None) -> str:
    return (value or "").strip().casefold()


def get_incident_for_assignment(db: Session, incident_id: int) -> Incident:
    incident = db.scalar(
        select(Incident)
        .options(
            joinedload(Incident.category),
            joinedload(Incident.building),
        )
        .where(Incident.id == incident_id)
    )

    if incident is None:
        raise ValueError("Incident not found.")

    if incident.status in {"Closed", "Resolved", "Cancelled"}:
        raise ValueError(
            "Closed, resolved, or cancelled incidents cannot be assigned."
        )

    return incident


def get_service_mappings(
    db: Session,
    incident: Incident,
) -> list[ServiceMapping]:
    mappings = list(
        db.scalars(
            select(ServiceMapping)
            .options(joinedload(ServiceMapping.vendor))
            .where(
                ServiceMapping.category_id == incident.category_id,
                ServiceMapping.is_active.is_(True),
                ServiceMapping.auto_assign.is_(True),
                or_(
                    ServiceMapping.building_id == incident.building_id,
                    ServiceMapping.building_id.is_(None),
                ),
            )
            .order_by(
                case(
                    (ServiceMapping.building_id == incident.building_id, 0),
                    else_=1,
                ),
                ServiceMapping.id.asc(),
            )
        ).all()
    )

    if not mappings:
        raise ValueError(
            "No active service mapping is configured for this incident "
            "category and building."
        )

    building_specific = [
        mapping
        for mapping in mappings
        if mapping.building_id == incident.building_id
    ]

    return building_specific or mappings


def get_candidate_technicians(
    db: Session,
    mappings: Iterable[ServiceMapping],
    excluded_technician_ids: set[int] | None = None,
) -> list[tuple[Technician, ServiceMapping]]:
    excluded_technician_ids = excluded_technician_ids or set()
    candidates: list[tuple[Technician, ServiceMapping]] = []
    seen: set[tuple[int, int]] = set()

    for mapping in mappings:
        query = (
            select(Technician)
            .options(joinedload(Technician.vendor))
            .where(
                Technician.vendor_id == mapping.vendor_id,
                Technician.is_active.is_(True),
                Technician.active_status == "Active",
                Technician.availability.in_({"Available", "Busy"}),
            )
        )

        if excluded_technician_ids:
            query = query.where(
                Technician.id.notin_(excluded_technician_ids)
            )

        technicians = db.scalars(
            query.order_by(
                Technician.availability.asc(),
                Technician.id.asc(),
            )
        ).all()

        for technician in technicians:
            key = (technician.id, mapping.id)
            if key in seen:
                continue
            seen.add(key)
            candidates.append((technician, mapping))

    return candidates


def get_assignment_statistics(
    db: Session,
    technician_ids: list[int],
) -> dict[int, dict[str, int]]:
    if not technician_ids:
        return {}

    rows = db.execute(
        select(
            IncidentAssignment.technician_id,
            func.count(IncidentAssignment.id).label("total_jobs"),
            func.sum(
                case(
                    (
                        IncidentAssignment.assignment_status.in_(
                            ACTIVE_ASSIGNMENT_STATUSES
                        ),
                        1,
                    ),
                    else_=0,
                )
            ).label("active_jobs"),
            func.sum(
                case(
                    (IncidentAssignment.assignment_status == "Completed", 1),
                    else_=0,
                )
            ).label("completed_jobs"),
            func.sum(
                case(
                    (IncidentAssignment.assignment_status == "Declined", 1),
                    else_=0,
                )
            ).label("declined_jobs"),
        )
        .where(IncidentAssignment.technician_id.in_(technician_ids))
        .group_by(IncidentAssignment.technician_id)
    ).all()

    stats = {
        technician_id: {
            "total_jobs": 0,
            "active_jobs": 0,
            "completed_jobs": 0,
            "declined_jobs": 0,
        }
        for technician_id in technician_ids
    }

    for row in rows:
        stats[row.technician_id] = {
            "total_jobs": int(row.total_jobs or 0),
            "active_jobs": int(row.active_jobs or 0),
            "completed_jobs": int(row.completed_jobs or 0),
            "declined_jobs": int(row.declined_jobs or 0),
        }

    return stats


def score_technician(
    incident: Incident,
    technician: Technician,
    mapping: ServiceMapping,
    statistics: dict[str, int],
) -> TechnicianScore:
    active_jobs = statistics["active_jobs"]
    total_jobs = statistics["total_jobs"]
    completed_jobs = statistics["completed_jobs"]
    declined_jobs = statistics["declined_jobs"]

    workload_score = max(0.0, 35.0 - (active_jobs * 8.0))
    availability_score = 20.0 if technician.availability == "Available" else 6.0
    vendor_match_score = 15.0
    building_match_score = (
        15.0 if mapping.building_id == incident.building_id else 7.0
    )
    department_match_score = (
        10.0
        if _normalise(technician.department) == _normalise(mapping.department)
        else 0.0
    )

    completion_score = round(
        _percentage(completed_jobs, total_jobs) * 0.03,
        2,
    )
    acceptance_score = round(
        _percentage(total_jobs - declined_jobs, total_jobs) * 0.02,
        2,
    )
    experience_score = min(completed_jobs * 0.25, 3.0)

    total_score = round(
        workload_score
        + availability_score
        + vendor_match_score
        + building_match_score
        + department_match_score
        + completion_score
        + acceptance_score
        + experience_score,
        2,
    )

    return TechnicianScore(
        technician=technician,
        service_mapping=mapping,
        active_job_count=active_jobs,
        total_job_count=total_jobs,
        completed_job_count=completed_jobs,
        declined_job_count=declined_jobs,
        workload_score=workload_score,
        availability_score=availability_score,
        vendor_match_score=vendor_match_score,
        building_match_score=building_match_score,
        department_match_score=department_match_score,
        completion_score=completion_score,
        acceptance_score=acceptance_score,
        experience_score=experience_score,
        total_score=total_score,
    )


def rank_technicians(
    db: Session,
    incident: Incident,
    excluded_technician_ids: set[int] | None = None,
) -> list[TechnicianScore]:
    mappings = get_service_mappings(db=db, incident=incident)
    candidates = get_candidate_technicians(
        db=db,
        mappings=mappings,
        excluded_technician_ids=excluded_technician_ids,
    )

    if not candidates:
        return []

    statistics = get_assignment_statistics(
        db=db,
        technician_ids=[technician.id for technician, _ in candidates],
    )

    ranked = [
        score_technician(
            incident=incident,
            technician=technician,
            mapping=mapping,
            statistics=statistics[technician.id],
        )
        for technician, mapping in candidates
    ]

    ranked.sort(
        key=lambda item: (
            -item.total_score,
            item.active_job_count,
            item.technician.id,
        )
    )

    return ranked


def select_best_technician(
    db: Session,
    incident: Incident,
    excluded_technician_ids: set[int] | None = None,
) -> TechnicianScore:
    ranked = rank_technicians(
        db=db,
        incident=incident,
        excluded_technician_ids=excluded_technician_ids,
    )

    if not ranked:
        raise ValueError(
            "No eligible technician is available for the configured "
            "service mappings."
        )

    return ranked[0]
