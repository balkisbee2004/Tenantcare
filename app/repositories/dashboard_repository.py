from datetime import datetime, timezone

from sqlalchemy import (
    Integer,
    and_,
    case,
    cast,
    extract,
    func,
    select,
)
from sqlalchemy.orm import Session

from app.models.building import Building
from app.models.incident import Incident
from app.models.incident_assignment import IncidentAssignment
from app.models.incident_category import IncidentCategory
from app.models.incident_sla import IncidentSLA
from app.models.technician import Technician
from app.models.unit import Unit
from app.models.vendor import Vendor


def _model_column(
    model,
    *names: str,
):
    """
    Returns the first matching SQLAlchemy model attribute.

    This keeps the dashboard compatible with slightly different
    field naming such as name/category_name/building_name.
    """
    for name in names:
        if hasattr(model, name):
            return getattr(model, name)

    raise AttributeError(
        f"None of these fields exist in "
        f"{model.__name__}: {', '.join(names)}"
    )


def _count(
    db: Session,
    model,
    *conditions,
) -> int:
    query = select(
        func.count()
    ).select_from(model)

    if conditions:
        query = query.where(*conditions)

    return int(
        db.scalar(query) or 0
    )


def _normalise_status(
    value: str,
) -> str:
    return value.strip().lower().replace(
        " ",
        "_",
    ).replace(
        "-",
        "_",
    )


def _count_incident_status(
    db: Session,
    *statuses: str,
) -> int:
    lowered = [
        status.strip().lower()
        for status in statuses
    ]

    return _count(
        db,
        Incident,
        func.lower(
            Incident.status
        ).in_(lowered),
    )


def _count_incident_priority(
    db: Session,
    priority: str,
) -> int:
    return _count(
        db,
        Incident,
        func.lower(
            Incident.priority
        ) == priority.lower(),
    )


def get_incident_summary(
    db: Session,
) -> dict:
    return {
        "total_incidents": _count(
            db,
            Incident,
        ),
        "new": _count_incident_status(
            db,
            "New",
        ),
        "awaiting_assignment": (
            _count_incident_status(
                db,
                "Awaiting Assignment",
            )
        ),
        "assigned": _count_incident_status(
            db,
            "Assigned",
        ),
        "accepted": _count_incident_status(
            db,
            "Accepted",
        ),
        "traveling": _count_incident_status(
            db,
            "Traveling",
            "Travel Started",
            "On The Way",
        ),
        "arrived": _count_incident_status(
            db,
            "Arrived",
        ),
        "in_progress": _count_incident_status(
            db,
            "In Progress",
            "Work Started",
        ),
        "paused": _count_incident_status(
            db,
            "Paused",
            "Work Paused",
        ),
        "work_completed": (
            _count_incident_status(
                db,
                "Work Completed",
                "Completed",
            )
        ),
        "pending_approval": (
            _count_incident_status(
                db,
                "Pending Approval",
                "Report Submitted",
            )
        ),
        "resolved": _count_incident_status(
            db,
            "Resolved",
        ),
        "closed": _count_incident_status(
            db,
            "Closed",
        ),
        "reopened": _count_incident_status(
            db,
            "Reopened",
        ),
    }


def get_priority_summary(
    db: Session,
) -> dict:
    return {
        "emergency": _count_incident_priority(
            db,
            "Emergency",
        ),
        "high": _count_incident_priority(
            db,
            "High",
        ),
        "medium": _count_incident_priority(
            db,
            "Medium",
        ),
        "low": _count_incident_priority(
            db,
            "Low",
        ),
    }


def get_technician_summary(
    db: Session,
) -> dict:
    availability_column = _model_column(
        Technician,
        "availability",
        "availability_status",
        "status",
    )

    is_active_column = getattr(
        Technician,
        "is_active",
        None,
    )

    total_technicians = _count(
        db,
        Technician,
    )

    available = _count(
        db,
        Technician,
        func.lower(
            availability_column
        ) == "available",
    )

    busy = _count(
        db,
        Technician,
        func.lower(
            availability_column
        ) == "busy",
    )

    on_leave = _count(
        db,
        Technician,
        func.lower(
            availability_column
        ).in_(
            [
                "on leave",
                "leave",
            ]
        ),
    )

    if is_active_column is not None:
        inactive = _count(
            db,
            Technician,
            is_active_column.is_(False),
        )
    else:
        inactive = _count(
            db,
            Technician,
            func.lower(
                availability_column
            ).in_(
                [
                    "inactive",
                    "offline",
                ]
            ),
        )

    return {
        "total_technicians": total_technicians,
        "available": available,
        "busy": busy,
        "inactive": inactive,
        "on_leave": on_leave,
    }


def get_vendor_summary(
    db: Session,
) -> dict:
    is_active_column = getattr(
        Vendor,
        "is_active",
        None,
    )

    total_vendors = _count(
        db,
        Vendor,
    )

    if is_active_column is not None:
        active_vendors = _count(
            db,
            Vendor,
            is_active_column.is_(True),
        )

        inactive_vendors = _count(
            db,
            Vendor,
            is_active_column.is_(False),
        )

    else:
        status_column = _model_column(
            Vendor,
            "status",
            "vendor_status",
        )

        active_vendors = _count(
            db,
            Vendor,
            func.lower(
                status_column
            ) == "active",
        )

        inactive_vendors = (
            total_vendors
            - active_vendors
        )

    return {
        "total_vendors": total_vendors,
        "active_vendors": active_vendors,
        "inactive_vendors": inactive_vendors,
    }


def get_property_summary(
    db: Session,
) -> dict:
    building_active_column = getattr(
        Building,
        "is_active",
        None,
    )

    total_buildings = _count(
        db,
        Building,
    )

    if building_active_column is not None:
        active_buildings = _count(
            db,
            Building,
            building_active_column.is_(True),
        )

        inactive_buildings = _count(
            db,
            Building,
            building_active_column.is_(False),
        )
    else:
        building_status_column = _model_column(
            Building,
            "status",
            "building_status",
        )

        active_buildings = _count(
            db,
            Building,
            func.lower(
                building_status_column
            ) == "active",
        )

        inactive_buildings = (
            total_buildings
            - active_buildings
        )

    occupancy_column = _model_column(
        Unit,
        "occupancy_status",
        "status",
        "unit_status",
    )

    total_units = _count(
        db,
        Unit,
    )

    occupied_units = _count(
        db,
        Unit,
        func.lower(
            occupancy_column
        ) == "occupied",
    )

    vacant_units = _count(
        db,
        Unit,
        func.lower(
            occupancy_column
        ) == "vacant",
    )

    maintenance_units = _count(
        db,
        Unit,
        func.lower(
            occupancy_column
        ).in_(
            [
                "maintenance",
                "under maintenance",
            ]
        ),
    )

    return {
        "total_buildings": total_buildings,
        "active_buildings": active_buildings,
        "inactive_buildings": inactive_buildings,
        "total_units": total_units,
        "occupied_units": occupied_units,
        "vacant_units": vacant_units,
        "maintenance_units": maintenance_units,
    }


def get_sla_summary(
    db: Session,
) -> dict:
    return {
        "total_sla_records": _count(
            db,
            IncidentSLA,
        ),
        "running": _count(
            db,
            IncidentSLA,
            func.lower(
                IncidentSLA.overall_status
            ) == "running",
        ),
        "warning": _count(
            db,
            IncidentSLA,
            func.lower(
                IncidentSLA.overall_status
            ) == "warning",
        ),
        "within_sla": _count(
            db,
            IncidentSLA,
            func.lower(
                IncidentSLA.overall_status
            ) == "within sla",
        ),
        "breached": _count(
            db,
            IncidentSLA,
            func.lower(
                IncidentSLA.overall_status
            ) == "breached",
        ),
        "response_breached": _count(
            db,
            IncidentSLA,
            IncidentSLA.response_breached.is_(
                True
            ),
        ),
        "resolution_breached": _count(
            db,
            IncidentSLA,
            IncidentSLA.resolution_breached.is_(
                True
            ),
        ),
    }


def get_dashboard_summary(
    db: Session,
) -> dict:
    return {
        "incidents": get_incident_summary(
            db
        ),
        "priorities": get_priority_summary(
            db
        ),
        "technicians": (
            get_technician_summary(db)
        ),
        "vendors": get_vendor_summary(
            db
        ),
        "properties": get_property_summary(
            db
        ),
        "sla": get_sla_summary(
            db
        ),
    }


def get_incidents_by_status(
    db: Session,
) -> list[dict]:
    rows = db.execute(
        select(
            Incident.status.label("label"),
            func.count(
                Incident.id
            ).label("value"),
        )
        .group_by(
            Incident.status
        )
        .order_by(
            func.count(
                Incident.id
            ).desc()
        )
    ).all()

    return [
        {
            "label": row.label or "Unknown",
            "value": int(row.value or 0),
        }
        for row in rows
    ]


def get_incidents_by_priority(
    db: Session,
) -> list[dict]:
    rows = db.execute(
        select(
            Incident.priority.label("label"),
            func.count(
                Incident.id
            ).label("value"),
        )
        .group_by(
            Incident.priority
        )
        .order_by(
            func.count(
                Incident.id
            ).desc()
        )
    ).all()

    return [
        {
            "label": row.label or "Unknown",
            "value": int(row.value or 0),
        }
        for row in rows
    ]


def get_incidents_by_category(
    db: Session,
) -> list[dict]:
    category_name_column = _model_column(
        IncidentCategory,
        "category_name",
        "name",
        "title",
    )

    rows = db.execute(
        select(
            category_name_column.label(
                "label"
            ),
            func.count(
                Incident.id
            ).label("value"),
        )
        .select_from(IncidentCategory)
        .outerjoin(
            Incident,
            Incident.category_id
            == IncidentCategory.id,
        )
        .group_by(
            IncidentCategory.id,
            category_name_column,
        )
        .order_by(
            func.count(
                Incident.id
            ).desc()
        )
    ).all()

    return [
        {
            "label": row.label or "Unknown",
            "value": int(row.value or 0),
        }
        for row in rows
    ]


def get_incidents_by_building(
    db: Session,
) -> list[dict]:
    building_name_column = _model_column(
        Building,
        "building_name",
        "name",
    )

    rows = db.execute(
        select(
            building_name_column.label(
                "label"
            ),
            func.count(
                Incident.id
            ).label("value"),
        )
        .select_from(Building)
        .outerjoin(
            Incident,
            Incident.building_id
            == Building.id,
        )
        .group_by(
            Building.id,
            building_name_column,
        )
        .order_by(
            func.count(
                Incident.id
            ).desc()
        )
    ).all()

    return [
        {
            "label": row.label or "Unknown",
            "value": int(row.value or 0),
        }
        for row in rows
    ]


def get_monthly_incident_trend(
    db: Session,
    year: int,
) -> list[dict]:
    issued_column = _model_column(
        Incident,
        "issued_at",
        "created_at",
    )

    resolved_column = _model_column(
        Incident,
        "resolved_at",
        "closed_at",
    )

    created_rows = db.execute(
        select(
            cast(
                extract(
                    "month",
                    issued_column,
                ),
                Integer,
            ).label("month_number"),
            func.count(
                Incident.id
            ).label("total"),
        )
        .where(
            extract(
                "year",
                issued_column,
            ) == year
        )
        .group_by(
            extract(
                "month",
                issued_column,
            )
        )
    ).all()

    resolved_rows = db.execute(
        select(
            cast(
                extract(
                    "month",
                    resolved_column,
                ),
                Integer,
            ).label("month_number"),
            func.count(
                Incident.id
            ).label("total"),
        )
        .where(
            resolved_column.is_not(None),
            extract(
                "year",
                resolved_column,
            ) == year,
        )
        .group_by(
            extract(
                "month",
                resolved_column,
            )
        )
    ).all()

    created_map = {
        int(row.month_number): int(
            row.total or 0
        )
        for row in created_rows
    }

    resolved_map = {
        int(row.month_number): int(
            row.total or 0
        )
        for row in resolved_rows
    }

    month_names = [
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ]

    return [
        {
            "month": month_names[
                month_number - 1
            ],
            "created": created_map.get(
                month_number,
                0,
            ),
            "resolved": resolved_map.get(
                month_number,
                0,
            ),
        }
        for month_number in range(1, 13)
    ]


def get_technician_performance(
    db: Session,
    limit: int = 20,
) -> list[dict]:
    technician_name_column = _model_column(
        Technician,
        "technician_name",
        "name",
        "full_name",
    )

    assignment_status_column = _model_column(
        IncidentAssignment,
        "assignment_status",
        "status",
    )

    rows = db.execute(
        select(
            Technician.id.label(
                "technician_id"
            ),
            technician_name_column.label(
                "technician_name"
            ),
            func.count(
                IncidentAssignment.id
            ).label(
                "total_assignments"
            ),
            func.sum(
                case(
                    (
                        func.lower(
                            assignment_status_column
                        )
                        == "accepted",
                        1,
                    ),
                    else_=0,
                )
            ).label(
                "accepted_assignments"
            ),
            func.sum(
                case(
                    (
                        func.lower(
                            assignment_status_column
                        ).in_(
                            [
                                "declined",
                                "rejected",
                            ]
                        ),
                        1,
                    ),
                    else_=0,
                )
            ).label(
                "declined_assignments"
            ),
            func.sum(
                case(
                    (
                        func.lower(
                            assignment_status_column
                        ).in_(
                            [
                                "completed",
                                "work completed",
                            ]
                        ),
                        1,
                    ),
                    else_=0,
                )
            ).label(
                "completed_assignments"
            ),
            func.sum(
                case(
                    (
                        func.lower(
                            Incident.status
                        )
                        == "resolved",
                        1,
                    ),
                    else_=0,
                )
            ).label(
                "resolved_incidents"
            ),
        )
        .select_from(Technician)
        .outerjoin(
            IncidentAssignment,
            IncidentAssignment.technician_id
            == Technician.id,
        )
        .outerjoin(
            Incident,
            Incident.id
            == IncidentAssignment.incident_id,
        )
        .group_by(
            Technician.id,
            technician_name_column,
        )
        .order_by(
            func.count(
                IncidentAssignment.id
            ).desc()
        )
        .limit(limit)
    ).all()

    return [
        {
            "technician_id": row.technician_id,
            "technician_name": (
                row.technician_name
                or "Unknown"
            ),
            "total_assignments": int(
                row.total_assignments or 0
            ),
            "accepted_assignments": int(
                row.accepted_assignments or 0
            ),
            "declined_assignments": int(
                row.declined_assignments or 0
            ),
            "completed_assignments": int(
                row.completed_assignments or 0
            ),
            "resolved_incidents": int(
                row.resolved_incidents or 0
            ),
        }
        for row in rows
    ]


def get_vendor_performance(
    db: Session,
    limit: int = 20,
) -> list[dict]:
    vendor_name_column = _model_column(
        Vendor,
        "vendor_name",
        "company_name",
        "name",
    )

    technician_vendor_column = _model_column(
        Technician,
        "vendor_id",
    )

    assignment_status_column = _model_column(
        IncidentAssignment,
        "assignment_status",
        "status",
    )

    rows = db.execute(
        select(
            Vendor.id.label(
                "vendor_id"
            ),
            vendor_name_column.label(
                "vendor_name"
            ),
            func.count(
                func.distinct(
                    Technician.id
                )
            ).label(
                "total_technicians"
            ),
            func.count(
                IncidentAssignment.id
            ).label(
                "total_assignments"
            ),
            func.sum(
                case(
                    (
                        func.lower(
                            assignment_status_column
                        ).in_(
                            [
                                "completed",
                                "work completed",
                            ]
                        ),
                        1,
                    ),
                    else_=0,
                )
            ).label(
                "completed_assignments"
            ),
            func.sum(
                case(
                    (
                        func.lower(
                            Incident.status
                        )
                        == "resolved",
                        1,
                    ),
                    else_=0,
                )
            ).label(
                "resolved_incidents"
            ),
        )
        .select_from(Vendor)
        .outerjoin(
            Technician,
            technician_vendor_column
            == Vendor.id,
        )
        .outerjoin(
            IncidentAssignment,
            IncidentAssignment.technician_id
            == Technician.id,
        )
        .outerjoin(
            Incident,
            Incident.id
            == IncidentAssignment.incident_id,
        )
        .group_by(
            Vendor.id,
            vendor_name_column,
        )
        .order_by(
            func.count(
                IncidentAssignment.id
            ).desc()
        )
        .limit(limit)
    ).all()

    return [
        {
            "vendor_id": row.vendor_id,
            "vendor_name": (
                row.vendor_name
                or "Unknown"
            ),
            "total_technicians": int(
                row.total_technicians or 0
            ),
            "total_assignments": int(
                row.total_assignments or 0
            ),
            "completed_assignments": int(
                row.completed_assignments or 0
            ),
            "resolved_incidents": int(
                row.resolved_incidents or 0
            ),
        }
        for row in rows
    ]