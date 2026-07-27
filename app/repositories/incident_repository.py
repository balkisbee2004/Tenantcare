from datetime import datetime, timezone
from sqlalchemy import exists
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.incident import Incident, IncidentHistory
from app.models.incident_category import IncidentCategory
from app.models.incident_type import IncidentType
from app.models.tenant import Tenant
from app.models.unit import Unit
from app.schemas.incident import (
    IncidentCreate,
    IncidentUpdate,
)
from app.services.notification_service import (
    notify_incident_created,
)
from app.services.sla_service import create_incident_sla
from app.models.building import Building
from app.models.incident_assignment import IncidentAssignment
from app.models.technician import Technician
from app.models.vendor import Vendor
def generate_ticket_number(
    db: Session,
) -> str:
    query = (
        select(Incident.ticket_number)
        .order_by(Incident.id.desc())
        .limit(1)
    )

    latest_ticket = (
        db.execute(query)
        .scalar_one_or_none()
    )

    if latest_ticket is None:
        return "INC-000001"

    try:
        latest_number = int(
            latest_ticket.replace(
                "INC-",
                "",
            )
        )
    except ValueError:
        latest_number = 0

    return f"INC-{latest_number + 1:06d}"


def incident_load_options():
    return (
        joinedload(Incident.history),

        joinedload(Incident.tenant),

        joinedload(Incident.building),

        joinedload(Incident.unit),

        joinedload(Incident.category),

        joinedload(Incident.incident_type),

        joinedload(Incident.sla),

        joinedload(Incident.assignments)
            .joinedload(IncidentAssignment.technician),

        joinedload(Incident.assignments)
            .joinedload(IncidentAssignment.vendor),
    )


def get_incident(
    db: Session,
    incident_id: int,
) -> Incident | None:
    query = (
        select(Incident)
        .options(
            *incident_load_options()
        )
        .where(
            Incident.id == incident_id
        )
    )

    return (
        db.execute(query)
        .scalars()
        .unique()
        .one_or_none()
    )


def get_incident_by_ticket(
    db: Session,
    ticket_number: str,
) -> Incident | None:
    query = (
        select(Incident)
        .options(
            *incident_load_options()
        )
        .where(
            Incident.ticket_number
            == ticket_number.strip().upper()
        )
    )

    return (
        db.execute(query)
        .scalars()
        .unique()
        .one_or_none()
    )


def _apply_incident_filters(
    query,
    search: str | None = None,
    incident_status: str | None = None,
    scope: str | None = None,
    category_id: int | None = None,
    incident_type_id: int | None = None,
    priority: str | None = None,
    tenant_id: int | None = None,
    building_id: int | None = None,
    unit_id: int | None = None,
):
    if search:
        search_value = f"%{search.strip()}%"
        technician_search = exists(
            select(1)
            .select_from(IncidentAssignment)
            .join(
                Technician,
                Technician.id == IncidentAssignment.technician_id,
            )
            .where(
                IncidentAssignment.incident_id == Incident.id,
                Technician.technician_name.ilike(search_value),
            )
        )
        query = query.where(
            or_(
                Incident.ticket_number.ilike(
                    search_value
                ),
                Incident.issue_description.ilike(
                    search_value
                ),
                Incident.issued_by_name.ilike(
                    search_value
                ),
                Incident.status.ilike(
                    search_value
                ),
                Incident.priority.ilike(
                    search_value
                ),
                Incident.incident_scope.ilike(
                    search_value
                ),
                IncidentCategory.category_name.ilike(
                    search_value
                ),
                IncidentType.type_name.ilike(
                    search_value
                ),
                Tenant.tenant_name.ilike(
                    search_value
                ),
                Tenant.tenant_code.ilike(
                    search_value
                ),
                Tenant.phone.ilike(
                    search_value
                ),
                Building.building_name.ilike(
                    search_value
                ),
                Building.building_code.ilike(
                    search_value
                ),
                Unit.unit_number.ilike(
                    search_value
                ),
                Unit.unit_code.ilike(
                    search_value
                ),
                Incident.ticket_number == "THIS_WILL_NEVER_MATCH",
            )
        )

    if incident_status:
        query = query.where(
            Incident.status == incident_status
        )

    if scope:
        query = query.where(
            Incident.incident_scope == scope
        )

    if category_id is not None:
        query = query.where(
            Incident.category_id == category_id
        )

    if incident_type_id is not None:
        query = query.where(
            Incident.incident_type_id
            == incident_type_id
        )

    if priority:
        query = query.where(
            Incident.priority == priority
        )

    if tenant_id is not None:
        query = query.where(
            Incident.tenant_id == tenant_id
        )

    if building_id is not None:
        query = query.where(
            Incident.building_id == building_id
        )

    if unit_id is not None:
        query = query.where(
            Incident.unit_id == unit_id
        )

    return query

def get_incidents(
    db: Session,
    search: str | None = None,
    incident_status: str | None = None,
    scope: str | None = None,
    category_id: int | None = None,
    incident_type_id: int | None = None,
    priority: str | None = None,
    tenant_id: int | None = None,
    building_id: int | None = None,
    unit_id: int | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[Incident]:
    query = (
        select(Incident)
        .join(
            IncidentCategory,
            Incident.category_id
            == IncidentCategory.id,
        )
        .join(
            IncidentType,
            Incident.incident_type_id
            == IncidentType.id,
        )
        .options(
            *incident_load_options()
        )
    )

    query = _apply_incident_filters(
        query=query,
        search=search,
        incident_status=incident_status,
        scope=scope,
        category_id=category_id,
        incident_type_id=incident_type_id,
        priority=priority,
        tenant_id=tenant_id,
        building_id=building_id,
        unit_id=unit_id,
    )

    query = (
        query.order_by(
            Incident.issued_at.desc()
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


def count_incidents(
    db: Session,
    search: str | None = None,
    incident_status: str | None = None,
    scope: str | None = None,
    category_id: int | None = None,
    incident_type_id: int | None = None,
    priority: str | None = None,
    tenant_id: int | None = None,
    building_id: int | None = None,
    unit_id: int | None = None,
) -> int:
    query = (
        select(func.count(Incident.id))
        .join(
            IncidentCategory,
            Incident.category_id
            == IncidentCategory.id,
        )
        .join(
            IncidentType,
            Incident.incident_type_id
            == IncidentType.id,
        )
    )

    query = _apply_incident_filters(
        query=query,
        search=search,
        incident_status=incident_status,
        scope=scope,
        category_id=category_id,
        incident_type_id=incident_type_id,
        priority=priority,
        tenant_id=tenant_id,
        building_id=building_id,
        unit_id=unit_id,
    )

    return int(
        db.execute(query).scalar_one()
    )


def create_incident(
    db: Session,
    data: IncidentCreate,
) -> Incident:
    tenant = db.get(
        Tenant,
        data.tenant_id,
    )

    if tenant is None:
        raise ValueError(
            "Tenant does not exist."
        )

    if not tenant.is_active:
        raise ValueError(
            "Tenant is inactive."
        )

    if tenant.unit_id is None:
        raise ValueError(
            "Tenant is not assigned to a unit."
        )

    unit = db.get(
        Unit,
        tenant.unit_id,
    )

    if unit is None:
        raise ValueError(
            "Tenant unit does not exist."
        )

    category = db.get(
        IncidentCategory,
        data.category_id,
    )

    if category is None:
        raise ValueError(
            "Incident category does not exist."
        )

    if not category.is_active:
        raise ValueError(
            "Incident category is inactive."
        )

    incident_type = db.get(
        IncidentType,
        data.incident_type_id,
    )

    if incident_type is None:
        raise ValueError(
            "Incident type does not exist."
        )

    if not incident_type.is_active:
        raise ValueError(
            "Incident type is inactive."
        )

    if (
        incident_type.category_id
        != category.id
    ):
        raise ValueError(
            "Selected incident type does not "
            "belong to the selected category."
        )

    description = (
        data.issue_description.strip()
    )

    issued_by_name = (
        data.issued_by_name.strip()
    )

    selected_priority = (
        data.priority
        or incident_type.default_priority
        or category.default_priority
        or "Medium"
    )

    incident = Incident(
        ticket_number=generate_ticket_number(
            db
        ),
        tenant_id=tenant.id,
        building_id=unit.building_id,
        unit_id=(
            unit.id
            if data.incident_scope == "Unit"
            else None
        ),
        category_id=category.id,
        incident_type_id=incident_type.id,
        incident_scope=data.incident_scope,
        priority=selected_priority,
        issue_description=description,
        status="New",
        issued_scope=data.incident_scope,
        issued_category=category.category_name,
        issued_type=incident_type.type_name,
        issued_priority=selected_priority,
        issued_by_role="Tenant",
        issued_by_name=issued_by_name,
        last_updated_by_role="Tenant",
        last_updated_by_name=issued_by_name,
    )

    try:
        db.add(incident)
        db.flush()

        history = IncidentHistory(
            incident_id=incident.id,
            event_type="Ticket Issued",
            old_status=None,
            new_status="New",
            field_name=None,
            old_value=None,
            new_value=None,
            changed_by_role="Tenant",
            changed_by_name=issued_by_name,
            remarks=(
                f"Ticket {incident.ticket_number} issued. "
                f"Scope: {data.incident_scope}; "
                f"Category: {category.category_name}; "
                f"Type: {incident_type.type_name}; "
                f"Priority: {selected_priority}."
            ),
        )

        db.add(history)

        create_incident_sla(
            db=db,
            incident=incident,
        )

        notify_incident_created(
            db=db,
            incident=incident,
        )

        db.commit()

    except Exception:
        db.rollback()
        raise

    return get_incident(
        db=db,
        incident_id=incident.id,
    )


def update_incident(
    db: Session,
    incident_id: int,
    data: IncidentUpdate,
) -> Incident | None:
    incident = get_incident(
        db=db,
        incident_id=incident_id,
    )

    if incident is None:
        return None

    update_data = data.model_dump(
        exclude_unset=True
    )

    changed_by_name = update_data.pop(
        "changed_by_name"
    )
    changed_by_role = update_data.pop(
        "changed_by_role",
        "Admin",
    )
    remarks = update_data.pop(
        "remarks",
        None,
    )

    category = incident.category
    incident_type = incident.incident_type

    if "category_id" in update_data:
        category = db.get(
            IncidentCategory,
            update_data["category_id"],
        )

        if category is None:
            raise ValueError(
                "Incident category does not exist."
            )

        if not category.is_active:
            raise ValueError(
                "Incident category is inactive."
            )

    if "incident_type_id" in update_data:
        incident_type = db.get(
            IncidentType,
            update_data["incident_type_id"],
        )

        if incident_type is None:
            raise ValueError(
                "Incident type does not exist."
            )

        if not incident_type.is_active:
            raise ValueError(
                "Incident type is inactive."
            )

    if (
        category is not None
        and incident_type is not None
        and incident_type.category_id
        != category.id
    ):
        raise ValueError(
            "Selected incident type does not "
            "belong to the selected category."
        )

    changes: list[tuple[str, str | None, str | None]] = []

    for field_name, new_value in update_data.items():
        old_value = getattr(
            incident,
            field_name,
        )

        if old_value == new_value:
            continue

        setattr(
            incident,
            field_name,
            new_value,
        )

        changes.append(
            (
                field_name,
                None if old_value is None else str(old_value),
                None if new_value is None else str(new_value),
            )
        )

    if not changes:
        return incident

    if category is not None:
        incident.issued_category = (
            category.category_name
        )

    if incident_type is not None:
        incident.issued_type = (
            incident_type.type_name
        )

    incident.issued_scope = (
        incident.incident_scope
    )
    incident.issued_priority = (
        incident.priority
    )
    incident.last_updated_by_role = (
        changed_by_role
    )
    incident.last_updated_by_name = (
        changed_by_name
    )

    now = datetime.now(timezone.utc)

    if "status" in update_data:
        status_value = update_data["status"]

        status_timestamp_fields = {
            "Accepted": "accepted_at",
            "Declined": "declined_at",
            "Assigned": "assigned_at",
            "Work Started": "work_started_at",
            "Work Completed": "work_completed_at",
            "Resolved": "resolved_at",
            "Closed": "closed_at",
            "Reopened": "reopened_at",
            "Cancelled": "cancelled_at",
        }

        timestamp_field = (
            status_timestamp_fields.get(
                status_value
            )
        )

        if timestamp_field:
            setattr(
                incident,
                timestamp_field,
                now,
            )

    for field_name, old_value, new_value in changes:
        db.add(
            IncidentHistory(
                incident_id=incident.id,
                event_type=(
                    "Status Updated"
                    if field_name == "status"
                    else "Incident Updated"
                ),
                old_status=(
                    old_value
                    if field_name == "status"
                    else None
                ),
                new_status=(
                    new_value
                    if field_name == "status"
                    else None
                ),
                field_name=field_name,
                old_value=old_value,
                new_value=new_value,
                changed_by_role=changed_by_role,
                changed_by_name=changed_by_name,
                remarks=remarks,
            )
        )

    try:
        db.commit()

    except Exception:
        db.rollback()
        raise

    return get_incident(
        db=db,
        incident_id=incident.id,
    )


def delete_incident(
    db: Session,
    incident_id: int,
) -> tuple[int, str] | None:
    incident = db.get(
        Incident,
        incident_id,
    )

    if incident is None:
        return None

    ticket_number = (
        incident.ticket_number
    )

    try:
        db.delete(incident)
        db.commit()

    except Exception:
        db.rollback()
        raise

    return (
        incident_id,
        ticket_number,
    )
