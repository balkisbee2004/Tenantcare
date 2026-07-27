from datetime import (
    datetime,
    timedelta,
    timezone,
)

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.incident import Incident, IncidentHistory
from app.models.incident_sla import IncidentSLA
from app.models.sla_policy import SLAPolicy


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def ensure_timezone(
    value: datetime,
) -> datetime:
    if value.tzinfo is None:
        return value.replace(
            tzinfo=timezone.utc,
        )

    return value


def total_minutes(
    start: datetime,
    end: datetime,
) -> int:
    start = ensure_timezone(start)
    end = ensure_timezone(end)

    seconds = (
        end - start
    ).total_seconds()

    return max(
        int(seconds // 60),
        0,
    )


def remaining_minutes(
    target_at: datetime,
    current_at: datetime,
) -> int:
    target_at = ensure_timezone(target_at)
    current_at = ensure_timezone(current_at)

    seconds = (
        target_at - current_at
    ).total_seconds()

    return int(seconds // 60)


def calculate_warning(
    elapsed_minutes: int,
    target_minutes: int,
    warning_percentage: int,
) -> bool:
    if target_minutes <= 0:
        return False

    used_percentage = (
        elapsed_minutes
        / target_minutes
    ) * 100

    return used_percentage >= warning_percentage


def get_active_policy(
    db: Session,
    priority: str,
) -> SLAPolicy:
    policy = db.scalar(
        select(SLAPolicy)
        .where(
            SLAPolicy.priority == priority,
            SLAPolicy.is_active.is_(True),
        )
    )

    if policy is None:
        raise ValueError(
            f"No active SLA policy exists for priority "
            f"{priority}."
        )

    return policy


def add_sla_history(
    db: Session,
    incident: Incident,
    event_type: str,
    changed_by_role: str,
    changed_by_name: str,
    remarks: str,
) -> None:
    db.add(
        IncidentHistory(
            incident_id=incident.id,
            event_type=event_type,
            old_status=incident.status,
            new_status=incident.status,
            changed_by_role=changed_by_role,
            changed_by_name=changed_by_name,
            remarks=remarks,
        )
    )


def create_incident_sla(
    db: Session,
    incident: Incident,
) -> IncidentSLA:
    existing = db.scalar(
        select(IncidentSLA)
        .where(
            IncidentSLA.incident_id
            == incident.id
        )
    )

    if existing is not None:
        return existing

    policy = get_active_policy(
        db=db,
        priority=incident.priority,
    )

    started_at = ensure_timezone(
        incident.issued_at
        if incident.issued_at is not None
        else utc_now()
    )

    response_target_at = (
        started_at
        + timedelta(
            minutes=policy.response_minutes
        )
    )

    resolution_target_at = (
        started_at
        + timedelta(
            minutes=policy.resolution_minutes
        )
    )

    sla = IncidentSLA(
        incident_id=incident.id,
        policy_id=policy.id,
        priority=incident.priority,
        response_minutes=policy.response_minutes,
        resolution_minutes=policy.resolution_minutes,
        warning_percentage=policy.warning_percentage,
        sla_started_at=started_at,
        response_target_at=response_target_at,
        resolution_target_at=resolution_target_at,
        response_status="Running",
        resolution_status="Running",
        overall_status="Running",
        response_breached=False,
        resolution_breached=False,
        response_delay_minutes=0,
        resolution_delay_minutes=0,
        response_remaining_minutes=(
            policy.response_minutes
        ),
        resolution_remaining_minutes=(
            policy.resolution_minutes
        ),
        response_warning=False,
        resolution_warning=False,
        last_calculated_at=utc_now(),
    )

    db.add(sla)
    db.flush()

    add_sla_history(
        db=db,
        incident=incident,
        event_type="SLA Started",
        changed_by_role="System",
        changed_by_name="SLA Engine",
        remarks=(
            f"SLA started using policy "
            f"{policy.policy_code}. "
            f"Response target: "
            f"{response_target_at.isoformat()}; "
            f"resolution target: "
            f"{resolution_target_at.isoformat()}."
        ),
    )

    return sla


def refresh_sla_status(
    sla: IncidentSLA,
    current_at: datetime | None = None,
) -> IncidentSLA:
    now = ensure_timezone(
        current_at or utc_now()
    )

    started_at = ensure_timezone(
        sla.sla_started_at
    )

    response_target = ensure_timezone(
        sla.response_target_at
    )

    resolution_target = ensure_timezone(
        sla.resolution_target_at
    )

    if sla.response_completed_at is None:
        elapsed = total_minutes(
            started_at,
            now,
        )

        remaining = remaining_minutes(
            response_target,
            now,
        )

        sla.response_remaining_minutes = max(
            remaining,
            0,
        )

        sla.response_warning = calculate_warning(
            elapsed_minutes=elapsed,
            target_minutes=sla.response_minutes,
            warning_percentage=sla.warning_percentage,
        )

        if now > response_target:
            sla.response_status = "Breached"
            sla.response_breached = True
            sla.response_delay_minutes = total_minutes(
                response_target,
                now,
            )
            sla.response_remaining_minutes = 0
        else:
            sla.response_status = "Running"
            sla.response_breached = False
            sla.response_delay_minutes = 0

    else:
        completed_at = ensure_timezone(
            sla.response_completed_at
        )

        duration = total_minutes(
            started_at,
            completed_at,
        )

        sla.response_duration_minutes = duration
        sla.response_remaining_minutes = 0
        sla.response_warning = False

        if completed_at > response_target:
            sla.response_status = "Breached"
            sla.response_breached = True
            sla.response_delay_minutes = total_minutes(
                response_target,
                completed_at,
            )
        else:
            sla.response_status = "Within SLA"
            sla.response_breached = False
            sla.response_delay_minutes = 0

    if sla.resolution_completed_at is None:
        elapsed = total_minutes(
            started_at,
            now,
        )

        remaining = remaining_minutes(
            resolution_target,
            now,
        )

        sla.resolution_remaining_minutes = max(
            remaining,
            0,
        )

        sla.resolution_warning = calculate_warning(
            elapsed_minutes=elapsed,
            target_minutes=sla.resolution_minutes,
            warning_percentage=sla.warning_percentage,
        )

        if now > resolution_target:
            sla.resolution_status = "Breached"
            sla.resolution_breached = True
            sla.resolution_delay_minutes = total_minutes(
                resolution_target,
                now,
            )
            sla.resolution_remaining_minutes = 0
        else:
            sla.resolution_status = "Running"
            sla.resolution_breached = False
            sla.resolution_delay_minutes = 0

    else:
        completed_at = ensure_timezone(
            sla.resolution_completed_at
        )

        duration = total_minutes(
            started_at,
            completed_at,
        )

        sla.resolution_duration_minutes = duration
        sla.resolution_remaining_minutes = 0
        sla.resolution_warning = False

        if completed_at > resolution_target:
            sla.resolution_status = "Breached"
            sla.resolution_breached = True
            sla.resolution_delay_minutes = total_minutes(
                resolution_target,
                completed_at,
            )
        else:
            sla.resolution_status = "Within SLA"
            sla.resolution_breached = False
            sla.resolution_delay_minutes = 0

    if (
        sla.response_breached
        or sla.resolution_breached
    ):
        sla.overall_status = "Breached"

    elif (
        sla.response_completed_at is not None
        and sla.resolution_completed_at is not None
    ):
        sla.overall_status = "Within SLA"

    elif (
        sla.response_warning
        or sla.resolution_warning
    ):
        sla.overall_status = "Warning"

    else:
        sla.overall_status = "Running"

    sla.last_calculated_at = now

    return sla


def complete_response_sla(
    db: Session,
    incident: Incident,
    completed_at: datetime,
    changed_by_name: str,
) -> IncidentSLA | None:
    sla = db.scalar(
        select(IncidentSLA)
        .where(
            IncidentSLA.incident_id
            == incident.id
        )
    )

    if sla is None:
        sla = create_incident_sla(
            db=db,
            incident=incident,
        )

    if sla.response_completed_at is not None:
        return sla

    sla.response_completed_at = ensure_timezone(
        completed_at
    )

    refresh_sla_status(
        sla=sla,
        current_at=completed_at,
    )

    add_sla_history(
        db=db,
        incident=incident,
        event_type="Response SLA Completed",
        changed_by_role="Technician",
        changed_by_name=changed_by_name,
        remarks=(
            f"Response SLA completed with status "
            f"{sla.response_status}. "
            f"Duration: "
            f"{sla.response_duration_minutes} minutes."
        ),
    )

    return sla


def complete_resolution_sla(
    db: Session,
    incident: Incident,
    completed_at: datetime,
    changed_by_role: str,
    changed_by_name: str,
) -> IncidentSLA | None:
    sla = db.scalar(
        select(IncidentSLA)
        .where(
            IncidentSLA.incident_id
            == incident.id
        )
    )

    if sla is None:
        sla = create_incident_sla(
            db=db,
            incident=incident,
        )

    if sla.resolution_completed_at is not None:
        return sla

    sla.resolution_completed_at = ensure_timezone(
        completed_at
    )

    refresh_sla_status(
        sla=sla,
        current_at=completed_at,
    )

    add_sla_history(
        db=db,
        incident=incident,
        event_type="Resolution SLA Completed",
        changed_by_role=changed_by_role,
        changed_by_name=changed_by_name,
        remarks=(
            f"Resolution SLA completed with status "
            f"{sla.resolution_status}. "
            f"Duration: "
            f"{sla.resolution_duration_minutes} minutes."
        ),
    )

    return sla


def refresh_all_running_slas(
    db: Session,
    slas: list[IncidentSLA],
) -> int:
    refreshed_count = 0
    now = utc_now()

    for sla in slas:
        refresh_sla_status(
            sla=sla,
            current_at=now,
        )
        refreshed_count += 1

    if refreshed_count:
        db.commit()

    return refreshed_count