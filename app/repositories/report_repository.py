from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.building import Building
from app.models.incident import Incident
from app.models.incident_assignment import IncidentAssignment
from app.models.incident_category import IncidentCategory
from app.models.incident_sla import IncidentSLA
from app.models.incident_type import IncidentType
from app.models.technician import Technician
from app.models.tenant import Tenant
from app.models.unit import Unit
from app.models.vendor import Vendor


def _column(model, *names: str):
    for name in names:
        if hasattr(model, name):
            return getattr(model, name)

    raise AttributeError(
        f"Required field was not found in {model.__name__}: "
        f"{', '.join(names)}"
    )


def _optional_value(
    obj,
    *names: str,
    default=None,
):
    if obj is None:
        return default

    for name in names:
        if hasattr(obj, name):
            return getattr(obj, name)

    return default


def _normalise(value: str | None) -> str:
    return (
        value.strip().lower()
        if value
        else ""
    )


def _incident_date_column():
    return _column(
        Incident,
        "issued_at",
        "created_at",
        "date_of_incident",
    )


def _incident_created_column():
    return _column(
        Incident,
        "created_at",
        "issued_at",
    )


def _incident_resolved_column():
    for name in (
        "resolved_at",
        "verified_at",
        "closed_at",
    ):
        if hasattr(Incident, name):
            return getattr(Incident, name)

    return None


def _latest_assignment(
    db: Session,
    incident_id: int,
) -> IncidentAssignment | None:
    return db.scalar(
        select(IncidentAssignment)
        .where(
            IncidentAssignment.incident_id
            == incident_id
        )
        .order_by(
            IncidentAssignment.id.desc()
        )
        .limit(1)
    )


def _related_objects(
    db: Session,
    incident: Incident,
):
    tenant = None
    building = None
    unit = None
    category = None
    incident_type = None
    technician = None
    vendor = None
    sla = None

    tenant_id = _optional_value(
        incident,
        "tenant_id",
    )
    building_id = _optional_value(
        incident,
        "building_id",
    )
    unit_id = _optional_value(
        incident,
        "unit_id",
    )
    category_id = _optional_value(
        incident,
        "category_id",
        "incident_category_id",
    )
    incident_type_id = _optional_value(
        incident,
        "incident_type_id",
        "type_id",
    )

    if tenant_id:
        tenant = db.get(
            Tenant,
            tenant_id,
        )

    if building_id:
        building = db.get(
            Building,
            building_id,
        )

    if unit_id:
        unit = db.get(
            Unit,
            unit_id,
        )

    if category_id:
        category = db.get(
            IncidentCategory,
            category_id,
        )

    if incident_type_id:
        incident_type = db.get(
            IncidentType,
            incident_type_id,
        )

    assignment = _latest_assignment(
        db=db,
        incident_id=incident.id,
    )

    if assignment is not None:
        technician_id = _optional_value(
            assignment,
            "technician_id",
        )

        if technician_id:
            technician = db.get(
                Technician,
                technician_id,
            )

    if technician is not None:
        vendor_id = _optional_value(
            technician,
            "vendor_id",
        )

        if vendor_id:
            vendor = db.get(
                Vendor,
                vendor_id,
            )

    sla = db.scalar(
        select(IncidentSLA)
        .where(
            IncidentSLA.incident_id
            == incident.id
        )
    )

    return {
        "tenant": tenant,
        "building": building,
        "unit": unit,
        "category": category,
        "incident_type": incident_type,
        "assignment": assignment,
        "technician": technician,
        "vendor": vendor,
        "sla": sla,
    }


def get_incident_report(
    db: Session,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    building_id: int | None = None,
    unit_id: int | None = None,
    tenant_id: int | None = None,
    category_id: int | None = None,
    incident_type_id: int | None = None,
    technician_id: int | None = None,
    vendor_id: int | None = None,
    priority: str | None = None,
    incident_status: str | None = None,
    sla_status: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> dict:
    incident_date = _incident_date_column()

    query = select(Incident)

    if date_from is not None:
        query = query.where(
            incident_date >= date_from
        )

    if date_to is not None:
        query = query.where(
            incident_date <= date_to
        )

    if building_id is not None:
        query = query.where(
            Incident.building_id == building_id
        )

    if unit_id is not None:
        query = query.where(
            Incident.unit_id == unit_id
        )

    if tenant_id is not None:
        query = query.where(
            Incident.tenant_id == tenant_id
        )

    if category_id is not None:
        category_column = _column(
            Incident,
            "category_id",
            "incident_category_id",
        )

        query = query.where(
            category_column == category_id
        )

    if incident_type_id is not None:
        type_column = _column(
            Incident,
            "incident_type_id",
            "type_id",
        )

        query = query.where(
            type_column == incident_type_id
        )

    if priority:
        query = query.where(
            func.lower(Incident.priority)
            == priority.lower()
        )

    if incident_status:
        query = query.where(
            func.lower(Incident.status)
            == incident_status.lower()
        )

    query = query.order_by(
        incident_date.desc()
    )

    incidents = list(
        db.scalars(query).all()
    )

    filtered_items = []

    for incident in incidents:
        related = _related_objects(
            db=db,
            incident=incident,
        )

        assignment = related["assignment"]
        technician = related["technician"]
        vendor = related["vendor"]
        sla = related["sla"]

        current_technician_id = _optional_value(
            technician,
            "id",
        )

        current_vendor_id = _optional_value(
            vendor,
            "id",
        )

        current_sla_status = _optional_value(
            sla,
            "overall_status",
        )

        if (
            technician_id is not None
            and current_technician_id
            != technician_id
        ):
            continue

        if (
            vendor_id is not None
            and current_vendor_id != vendor_id
        ):
            continue

        if (
            sla_status
            and _normalise(current_sla_status)
            != _normalise(sla_status)
        ):
            continue

        tenant = related["tenant"]
        building = related["building"]
        unit = related["unit"]
        category = related["category"]
        incident_type = related[
            "incident_type"
        ]

        item = {
            "incident_id": incident.id,
            "ticket_number": _optional_value(
                incident,
                "ticket_number",
                "ticket_no",
                default=f"INC-{incident.id:06d}",
            ),
            "title": _optional_value(
                incident,
                "title",
                default="Untitled Incident",
            ),
            "description": _optional_value(
                incident,
                "description",
            ),
            "priority": _optional_value(
                incident,
                "priority",
                default="Unknown",
            ),
            "status": _optional_value(
                incident,
                "status",
                default="Unknown",
            ),
            "incident_date": _optional_value(
                incident,
                "issued_at",
                "date_of_incident",
                "created_at",
            ),
            "created_at": _optional_value(
                incident,
                "created_at",
                "issued_at",
            ),
            "resolved_at": _optional_value(
                incident,
                "resolved_at",
                "verified_at",
                "closed_at",
            ),
            "tenant_id": _optional_value(
                tenant,
                "id",
            ),
            "tenant_code": _optional_value(
                tenant,
                "tenant_code",
                "code",
            ),
            "tenant_name": _optional_value(
                tenant,
                "tenant_name",
                "full_name",
                "name",
            ),
            "tenant_phone": _optional_value(
                tenant,
                "phone",
                "phone_number",
                "mobile",
            ),
            "building_id": _optional_value(
                building,
                "id",
            ),
            "building_code": _optional_value(
                building,
                "building_code",
                "code",
            ),
            "building_name": _optional_value(
                building,
                "building_name",
                "name",
            ),
            "unit_id": _optional_value(
                unit,
                "id",
            ),
            "unit_code": _optional_value(
                unit,
                "unit_code",
                "code",
            ),
            "unit_number": str(
                _optional_value(
                    unit,
                    "unit_number",
                    "number",
                    default="",
                )
            )
            or None,
            "category_id": _optional_value(
                category,
                "id",
            ),
            "category_name": _optional_value(
                category,
                "category_name",
                "name",
                "title",
            ),
            "incident_type_id": (
                _optional_value(
                    incident_type,
                    "id",
                )
            ),
            "incident_type_name": (
                _optional_value(
                    incident_type,
                    "incident_type_name",
                    "type_name",
                    "name",
                    "title",
                )
            ),
            "assignment_id": _optional_value(
                assignment,
                "id",
            ),
            "assignment_status": (
                _optional_value(
                    assignment,
                    "assignment_status",
                    "status",
                )
            ),
            "technician_id": (
                current_technician_id
            ),
            "technician_code": (
                _optional_value(
                    technician,
                    "technician_code",
                    "code",
                )
            ),
            "technician_name": (
                _optional_value(
                    technician,
                    "technician_name",
                    "full_name",
                    "name",
                )
            ),
            "vendor_id": current_vendor_id,
            "vendor_code": _optional_value(
                vendor,
                "vendor_code",
                "code",
            ),
            "vendor_name": _optional_value(
                vendor,
                "vendor_name",
                "company_name",
                "name",
            ),
            "response_sla_status": (
                _optional_value(
                    sla,
                    "response_status",
                )
            ),
            "resolution_sla_status": (
                _optional_value(
                    sla,
                    "resolution_status",
                )
            ),
            "overall_sla_status": (
                current_sla_status
            ),
            "response_breached": (
                _optional_value(
                    sla,
                    "response_breached",
                )
            ),
            "resolution_breached": (
                _optional_value(
                    sla,
                    "resolution_breached",
                )
            ),
        }

        filtered_items.append(item)

    total_records = len(filtered_items)

    return {
        "total_records": total_records,
        "skip": skip,
        "limit": limit,
        "items": filtered_items[
            skip:skip + limit
        ],
    }


def get_building_report(
    db: Session,
) -> list[dict]:
    buildings = list(
        db.scalars(
            select(Building)
            .order_by(Building.id)
        ).all()
    )

    items = []

    for building in buildings:
        incidents = list(
            db.scalars(
                select(Incident)
                .where(
                    Incident.building_id
                    == building.id
                )
            ).all()
        )

        breached = 0

        for incident in incidents:
            sla = db.scalar(
                select(IncidentSLA)
                .where(
                    IncidentSLA.incident_id
                    == incident.id
                )
            )

            if (
                sla is not None
                and sla.overall_status
                == "Breached"
            ):
                breached += 1

        items.append(
            {
                "building_id": building.id,
                "building_code": (
                    _optional_value(
                        building,
                        "building_code",
                        "code",
                    )
                ),
                "building_name": (
                    _optional_value(
                        building,
                        "building_name",
                        "name",
                        default=(
                            f"Building {building.id}"
                        ),
                    )
                ),
                "total_incidents": len(
                    incidents
                ),
                "new_incidents": sum(
                    1
                    for item in incidents
                    if _normalise(item.status)
                    == "new"
                ),
                "in_progress_incidents": sum(
                    1
                    for item in incidents
                    if _normalise(item.status)
                    in {
                        "in progress",
                        "work started",
                        "accepted",
                        "traveling",
                        "arrived",
                    }
                ),
                "resolved_incidents": sum(
                    1
                    for item in incidents
                    if _normalise(item.status)
                    in {
                        "resolved",
                        "closed",
                    }
                ),
                "emergency_incidents": sum(
                    1
                    for item in incidents
                    if _normalise(
                        item.priority
                    )
                    == "emergency"
                ),
                "sla_breached_incidents": (
                    breached
                ),
            }
        )

    return items


def get_unit_report(
    db: Session,
    building_id: int | None = None,
) -> list[dict]:
    query = select(Unit)

    if building_id is not None:
        query = query.where(
            Unit.building_id == building_id
        )

    units = list(
        db.scalars(
            query.order_by(Unit.id)
        ).all()
    )

    items = []

    for unit in units:
        building = db.get(
            Building,
            unit.building_id,
        )

        incidents = list(
            db.scalars(
                select(Incident)
                .where(
                    Incident.unit_id
                    == unit.id
                )
            ).all()
        )

        breached = 0

        for incident in incidents:
            sla = db.scalar(
                select(IncidentSLA)
                .where(
                    IncidentSLA.incident_id
                    == incident.id
                )
            )

            if (
                sla is not None
                and sla.overall_status
                == "Breached"
            ):
                breached += 1

        items.append(
            {
                "unit_id": unit.id,
                "unit_code": _optional_value(
                    unit,
                    "unit_code",
                    "code",
                ),
                "unit_number": str(
                    _optional_value(
                        unit,
                        "unit_number",
                        "number",
                        default=unit.id,
                    )
                ),
                "building_id": (
                    unit.building_id
                ),
                "building_name": (
                    _optional_value(
                        building,
                        "building_name",
                        "name",
                    )
                ),
                "total_incidents": len(
                    incidents
                ),
                "open_incidents": sum(
                    1
                    for item in incidents
                    if _normalise(item.status)
                    not in {
                        "resolved",
                        "closed",
                        "cancelled",
                    }
                ),
                "resolved_incidents": sum(
                    1
                    for item in incidents
                    if _normalise(item.status)
                    in {
                        "resolved",
                        "closed",
                    }
                ),
                "emergency_incidents": sum(
                    1
                    for item in incidents
                    if _normalise(
                        item.priority
                    )
                    == "emergency"
                ),
                "sla_breached_incidents": (
                    breached
                ),
            }
        )

    return items


def get_technician_report(
    db: Session,
    vendor_id: int | None = None,
) -> list[dict]:
    query = select(Technician)

    if vendor_id is not None:
        query = query.where(
            Technician.vendor_id == vendor_id
        )

    technicians = list(
        db.scalars(
            query.order_by(Technician.id)
        ).all()
    )

    items = []

    for technician in technicians:
        vendor = None

        technician_vendor_id = (
            _optional_value(
                technician,
                "vendor_id",
            )
        )

        if technician_vendor_id:
            vendor = db.get(
                Vendor,
                technician_vendor_id,
            )

        assignments = list(
            db.scalars(
                select(IncidentAssignment)
                .where(
                    IncidentAssignment.technician_id
                    == technician.id
                )
            ).all()
        )

        resolved = 0
        breached = 0

        for assignment in assignments:
            incident = db.get(
                Incident,
                assignment.incident_id,
            )

            if incident is None:
                continue

            if _normalise(
                incident.status
            ) in {
                "resolved",
                "closed",
            }:
                resolved += 1

            sla = db.scalar(
                select(IncidentSLA)
                .where(
                    IncidentSLA.incident_id
                    == incident.id
                )
            )

            if (
                sla is not None
                and sla.overall_status
                == "Breached"
            ):
                breached += 1

        items.append(
            {
                "technician_id": (
                    technician.id
                ),
                "technician_code": (
                    _optional_value(
                        technician,
                        "technician_code",
                        "code",
                    )
                ),
                "technician_name": (
                    _optional_value(
                        technician,
                        "technician_name",
                        "full_name",
                        "name",
                        default=(
                            f"Technician "
                            f"{technician.id}"
                        ),
                    )
                ),
                "vendor_id": (
                    technician_vendor_id
                ),
                "vendor_name": (
                    _optional_value(
                        vendor,
                        "vendor_name",
                        "company_name",
                        "name",
                    )
                ),
                "total_assignments": len(
                    assignments
                ),
                "accepted_assignments": sum(
                    1
                    for item in assignments
                    if _normalise(
                        _optional_value(
                            item,
                            "assignment_status",
                            "status",
                        )
                    )
                    == "accepted"
                ),
                "declined_assignments": sum(
                    1
                    for item in assignments
                    if _normalise(
                        _optional_value(
                            item,
                            "assignment_status",
                            "status",
                        )
                    )
                    in {
                        "declined",
                        "rejected",
                    }
                ),
                "completed_assignments": sum(
                    1
                    for item in assignments
                    if _normalise(
                        _optional_value(
                            item,
                            "assignment_status",
                            "status",
                        )
                    )
                    in {
                        "completed",
                        "work completed",
                    }
                ),
                "resolved_incidents": resolved,
                "sla_breached_incidents": (
                    breached
                ),
            }
        )

    return items


def get_vendor_report(
    db: Session,
) -> list[dict]:
    vendors = list(
        db.scalars(
            select(Vendor)
            .order_by(Vendor.id)
        ).all()
    )

    items = []

    for vendor in vendors:
        technicians = list(
            db.scalars(
                select(Technician)
                .where(
                    Technician.vendor_id
                    == vendor.id
                )
            ).all()
        )

        technician_ids = [
            technician.id
            for technician in technicians
        ]

        assignments = []

        if technician_ids:
            assignments = list(
                db.scalars(
                    select(IncidentAssignment)
                    .where(
                        IncidentAssignment
                        .technician_id
                        .in_(technician_ids)
                    )
                ).all()
            )

        resolved = 0
        breached = 0

        for assignment in assignments:
            incident = db.get(
                Incident,
                assignment.incident_id,
            )

            if incident is None:
                continue

            if _normalise(
                incident.status
            ) in {
                "resolved",
                "closed",
            }:
                resolved += 1

            sla = db.scalar(
                select(IncidentSLA)
                .where(
                    IncidentSLA.incident_id
                    == incident.id
                )
            )

            if (
                sla is not None
                and sla.overall_status
                == "Breached"
            ):
                breached += 1

        items.append(
            {
                "vendor_id": vendor.id,
                "vendor_code": (
                    _optional_value(
                        vendor,
                        "vendor_code",
                        "code",
                    )
                ),
                "vendor_name": (
                    _optional_value(
                        vendor,
                        "vendor_name",
                        "company_name",
                        "name",
                        default=(
                            f"Vendor {vendor.id}"
                        ),
                    )
                ),
                "total_technicians": len(
                    technicians
                ),
                "total_assignments": len(
                    assignments
                ),
                "completed_assignments": sum(
                    1
                    for item in assignments
                    if _normalise(
                        _optional_value(
                            item,
                            "assignment_status",
                            "status",
                        )
                    )
                    in {
                        "completed",
                        "work completed",
                    }
                ),
                "resolved_incidents": resolved,
                "sla_breached_incidents": (
                    breached
                ),
            }
        )

    return items


def get_sla_report(
    db: Session,
    priority: str | None = None,
    overall_status: str | None = None,
    breached_only: bool = False,
) -> dict:
    query = select(IncidentSLA)

    if priority:
        query = query.where(
            func.lower(
                IncidentSLA.priority
            )
            == priority.lower()
        )

    if overall_status:
        query = query.where(
            func.lower(
                IncidentSLA.overall_status
            )
            == overall_status.lower()
        )

    if breached_only:
        query = query.where(
            (
                IncidentSLA.response_breached
                .is_(True)
            )
            |
            (
                IncidentSLA.resolution_breached
                .is_(True)
            )
        )

    records = list(
        db.scalars(
            query.order_by(
                IncidentSLA.created_at.desc()
            )
        ).all()
    )

    items = []

    for sla in records:
        incident = db.get(
            Incident,
            sla.incident_id,
        )

        if incident is None:
            continue

        related = _related_objects(
            db=db,
            incident=incident,
        )

        building = related["building"]
        unit = related["unit"]
        technician = related["technician"]
        vendor = related["vendor"]

        items.append(
            {
                "sla_id": sla.id,
                "incident_id": incident.id,
                "ticket_number": (
                    _optional_value(
                        incident,
                        "ticket_number",
                        "ticket_no",
                        default=(
                            f"INC-"
                            f"{incident.id:06d}"
                        ),
                    )
                ),
                "priority": sla.priority,
                "response_target_at": (
                    sla.response_target_at
                ),
                "resolution_target_at": (
                    sla.resolution_target_at
                ),
                "response_completed_at": (
                    sla.response_completed_at
                ),
                "resolution_completed_at": (
                    sla.resolution_completed_at
                ),
                "response_status": (
                    sla.response_status
                ),
                "resolution_status": (
                    sla.resolution_status
                ),
                "overall_status": (
                    sla.overall_status
                ),
                "response_breached": (
                    sla.response_breached
                ),
                "resolution_breached": (
                    sla.resolution_breached
                ),
                "response_delay_minutes": (
                    sla.response_delay_minutes
                ),
                "resolution_delay_minutes": (
                    sla.resolution_delay_minutes
                ),
                "building_name": (
                    _optional_value(
                        building,
                        "building_name",
                        "name",
                    )
                ),
                "unit_number": str(
                    _optional_value(
                        unit,
                        "unit_number",
                        "number",
                        default="",
                    )
                )
                or None,
                "technician_name": (
                    _optional_value(
                        technician,
                        "technician_name",
                        "full_name",
                        "name",
                    )
                ),
                "vendor_name": (
                    _optional_value(
                        vendor,
                        "vendor_name",
                        "company_name",
                        "name",
                    )
                ),
            }
        )

    return {
        "total_records": len(items),
        "items": items,
    }