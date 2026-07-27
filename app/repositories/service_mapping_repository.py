from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.building import Building
from app.models.incident_category import IncidentCategory
from app.models.service_mapping import ServiceMapping
from app.models.vendor import Vendor
from app.schemas.service_mapping import (
    ServiceMappingCreate,
    ServiceMappingUpdate,
)


def generate_mapping_code(
    db: Session,
) -> str:
    query = (
        select(ServiceMapping.mapping_code)
        .order_by(ServiceMapping.id.desc())
        .limit(1)
    )

    latest_code = (
        db.execute(query)
        .scalar_one_or_none()
    )

    if latest_code is None:
        return "MAP-000001"

    try:
        latest_number = int(
            latest_code.replace(
                "MAP-",
                "",
            )
        )
    except ValueError:
        latest_number = 0

    return f"MAP-{latest_number + 1:06d}"


def service_mapping_load_options():
    return (
        joinedload(ServiceMapping.category),
        joinedload(ServiceMapping.vendor),
        joinedload(ServiceMapping.building),
    )


def get_service_mapping(
    db: Session,
    mapping_id: int,
) -> ServiceMapping | None:
    query = (
        select(ServiceMapping)
        .options(
            *service_mapping_load_options()
        )
        .where(
            ServiceMapping.id == mapping_id
        )
    )

    return (
        db.execute(query)
        .scalars()
        .unique()
        .one_or_none()
    )


def get_service_mapping_by_code(
    db: Session,
    mapping_code: str,
) -> ServiceMapping | None:
    query = (
        select(ServiceMapping)
        .options(
            *service_mapping_load_options()
        )
        .where(
            ServiceMapping.mapping_code
            == mapping_code.strip().upper()
        )
    )

    return (
        db.execute(query)
        .scalars()
        .unique()
        .one_or_none()
    )


def get_service_mappings(
    db: Session,
    search: str | None = None,
    category_id: int | None = None,
    vendor_id: int | None = None,
    building_id: int | None = None,
    auto_assign: bool | None = None,
    is_active: bool | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[ServiceMapping]:
    query = (
        select(ServiceMapping)
        .join(
            IncidentCategory,
            ServiceMapping.category_id
            == IncidentCategory.id,
        )
        .join(
            Vendor,
            ServiceMapping.vendor_id
            == Vendor.id,
        )
        .outerjoin(
            Building,
            ServiceMapping.building_id
            == Building.id,
        )
        .options(
            *service_mapping_load_options()
        )
    )

    if search:
        search_value = f"%{search.strip()}%"

        query = query.where(
            or_(
                ServiceMapping.mapping_code.ilike(
                    search_value
                ),
                ServiceMapping.department.ilike(
                    search_value
                ),
                IncidentCategory.category_name.ilike(
                    search_value
                ),
                Vendor.vendor_name.ilike(
                    search_value
                ),
                Building.building_name.ilike(
                    search_value
                ),
                ServiceMapping.remarks.ilike(
                    search_value
                ),
            )
        )

    if category_id is not None:
        query = query.where(
            ServiceMapping.category_id
            == category_id
        )

    if vendor_id is not None:
        query = query.where(
            ServiceMapping.vendor_id
            == vendor_id
        )

    if building_id is not None:
        query = query.where(
            ServiceMapping.building_id
            == building_id
        )

    if auto_assign is not None:
        query = query.where(
            ServiceMapping.auto_assign
            == auto_assign
        )

    if is_active is not None:
        query = query.where(
            ServiceMapping.is_active
            == is_active
        )

    query = (
        query.order_by(
            ServiceMapping.created_at.desc()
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


def create_service_mapping(
    db: Session,
    data: ServiceMappingCreate,
) -> ServiceMapping:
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

    vendor = db.get(
        Vendor,
        data.vendor_id,
    )

    if vendor is None:
        raise ValueError(
            "Vendor does not exist."
        )

    if not vendor.is_active:
        raise ValueError(
            "Vendor is inactive."
        )

    if vendor.status != "Active":
        raise ValueError(
            "Vendor status is not Active."
        )

    building = None

    if data.building_id is not None:
        building = db.get(
            Building,
            data.building_id,
        )

        if building is None:
            raise ValueError(
                "Building does not exist."
            )

        if not building.is_active:
            raise ValueError(
                "Building is inactive."
            )

    duplicate_query = select(
        ServiceMapping
    ).where(
        ServiceMapping.category_id
        == data.category_id,
        ServiceMapping.vendor_id
        == data.vendor_id,
        ServiceMapping.building_id
        == data.building_id,
    )

    duplicate = (
        db.execute(duplicate_query)
        .scalar_one_or_none()
    )

    if duplicate is not None:
        raise ValueError(
            "Service mapping already exists."
        )

    mapping = ServiceMapping(
        mapping_code=generate_mapping_code(
            db
        ),
        category_id=data.category_id,
        vendor_id=data.vendor_id,
        building_id=data.building_id,
        department=data.department.strip(),
        sla_hours=data.sla_hours,
        auto_assign=data.auto_assign,
        priority_override=(
            data.priority_override.strip()
            if data.priority_override
            else None
        ),
        remarks=(
            data.remarks.strip()
            if data.remarks
            else None
        ),
        is_active=data.is_active,
    )

    try:
        db.add(mapping)
        db.commit()
        db.refresh(mapping)

    except Exception:
        db.rollback()
        raise

    return get_service_mapping(
        db=db,
        mapping_id=mapping.id,
    )


def update_service_mapping(
    db: Session,
    mapping_id: int,
    data: ServiceMappingUpdate,
) -> ServiceMapping:
    mapping = db.get(
        ServiceMapping,
        mapping_id,
    )

    if mapping is None:
        raise ValueError(
            "Service mapping does not exist."
        )

    update_data = data.model_dump(
        exclude_unset=True
    )

    if "department" in update_data:
        department = update_data["department"]

        if department is None:
            raise ValueError(
                "Department cannot be null."
            )

        department = department.strip()

        if len(department) < 2:
            raise ValueError(
                "Department must contain at least 2 characters."
            )

        update_data["department"] = department

    if "sla_hours" in update_data:
        sla_hours = update_data["sla_hours"]

        if sla_hours is None:
            raise ValueError(
                "SLA hours cannot be null."
            )

        if sla_hours < 1 or sla_hours > 720:
            raise ValueError(
                "SLA hours must be between 1 and 720."
            )

    if "priority_override" in update_data:
        priority_override = update_data[
            "priority_override"
        ]

        update_data["priority_override"] = (
            priority_override.strip()
            if priority_override
            else None
        )

    if "remarks" in update_data:
        remarks = update_data["remarks"]

        update_data["remarks"] = (
            remarks.strip()
            if remarks
            else None
        )

    for field, value in update_data.items():
        setattr(
            mapping,
            field,
            value,
        )

    try:
        db.commit()
        db.refresh(mapping)

    except Exception:
        db.rollback()
        raise

    return get_service_mapping(
        db=db,
        mapping_id=mapping.id,
    )


def delete_service_mapping(
    db: Session,
    mapping_id: int,
) -> None:
    mapping = db.get(
        ServiceMapping,
        mapping_id,
    )

    if mapping is None:
        raise ValueError(
            "Service mapping does not exist."
        )

    try:
        db.delete(mapping)
        db.commit()

    except Exception:
        db.rollback()
        raise


def find_assignment_mapping(
    db: Session,
    category_id: int,
    building_id: int,
) -> ServiceMapping | None:
    building_specific_query = (
        select(ServiceMapping)
        .options(
            *service_mapping_load_options()
        )
        .where(
            ServiceMapping.category_id
            == category_id,
            ServiceMapping.building_id
            == building_id,
            ServiceMapping.is_active.is_(True),
            ServiceMapping.auto_assign.is_(True),
        )
        .order_by(
            ServiceMapping.id.asc()
        )
        .limit(1)
    )

    mapping = (
        db.execute(building_specific_query)
        .scalars()
        .unique()
        .one_or_none()
    )

    if mapping is not None:
        return mapping

    global_query = (
        select(ServiceMapping)
        .options(
            *service_mapping_load_options()
        )
        .where(
            ServiceMapping.category_id
            == category_id,
            ServiceMapping.building_id.is_(None),
            ServiceMapping.is_active.is_(True),
            ServiceMapping.auto_assign.is_(True),
        )
        .order_by(
            ServiceMapping.id.asc()
        )
        .limit(1)
    )

    return (
        db.execute(global_query)
        .scalars()
        .unique()
        .one_or_none()
    )