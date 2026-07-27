from sqlalchemy import select
from sqlalchemy.orm import (
    Session,
    joinedload,
)

from app.models.incident_sla import IncidentSLA


def sla_load_options():
    return (
        joinedload(IncidentSLA.incident),
        joinedload(IncidentSLA.policy),
    )


def get_incident_sla(
    db: Session,
    sla_id: int,
) -> IncidentSLA | None:
    query = (
        select(IncidentSLA)
        .options(*sla_load_options())
        .where(
            IncidentSLA.id == sla_id
        )
    )

    return db.execute(
        query
    ).scalars().unique().one_or_none()


def get_sla_by_incident(
    db: Session,
    incident_id: int,
) -> IncidentSLA | None:
    query = (
        select(IncidentSLA)
        .options(*sla_load_options())
        .where(
            IncidentSLA.incident_id == incident_id
        )
    )

    return db.execute(
        query
    ).scalars().unique().one_or_none()


def get_incident_slas(
    db: Session,
    priority: str | None = None,
    response_status: str | None = None,
    resolution_status: str | None = None,
    overall_status: str | None = None,
    response_breached: bool | None = None,
    resolution_breached: bool | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[IncidentSLA]:
    query = (
        select(IncidentSLA)
        .options(*sla_load_options())
    )

    if priority:
        query = query.where(
            IncidentSLA.priority == priority
        )

    if response_status:
        query = query.where(
            IncidentSLA.response_status
            == response_status
        )

    if resolution_status:
        query = query.where(
            IncidentSLA.resolution_status
            == resolution_status
        )

    if overall_status:
        query = query.where(
            IncidentSLA.overall_status
            == overall_status
        )

    if response_breached is not None:
        query = query.where(
            IncidentSLA.response_breached
            == response_breached
        )

    if resolution_breached is not None:
        query = query.where(
            IncidentSLA.resolution_breached
            == resolution_breached
        )

    query = (
        query
        .order_by(
            IncidentSLA.created_at.desc()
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


def get_running_slas(
    db: Session,
) -> list[IncidentSLA]:
    query = (
        select(IncidentSLA)
        .options(*sla_load_options())
        .where(
            (
                IncidentSLA.response_status
                == "Running"
            )
            |
            (
                IncidentSLA.resolution_status
                == "Running"
            )
        )
        .order_by(
            IncidentSLA.response_target_at.asc()
        )
    )

    return list(
        db.execute(query)
        .scalars()
        .unique()
        .all()
    )