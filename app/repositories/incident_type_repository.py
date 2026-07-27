from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.incident_category import IncidentCategory
from app.models.incident_type import IncidentType
from app.schemas.incident_type import (
    IncidentTypeCreate,
    IncidentTypeUpdate,
)


def generate_type_code(db: Session) -> str:
    latest_id = db.scalar(
        select(func.max(IncidentType.id))
    )

    next_number = (latest_id or 0) + 1

    return f"TYP-{next_number:03d}"


def get_active_category(
    db: Session,
    category_id: int,
) -> IncidentCategory:
    category = db.get(
        IncidentCategory,
        category_id,
    )

    if category is None:
        raise ValueError(
            "Incident category not found."
        )

    if not category.is_active:
        raise ValueError(
            "Incident category is inactive."
        )

    return category


def create_incident_type(
    db: Session,
    data: IncidentTypeCreate,
) -> IncidentType:
    get_active_category(
        db=db,
        category_id=data.category_id,
    )

    duplicate = db.scalar(
        select(IncidentType).where(
            IncidentType.category_id
            == data.category_id,
            func.lower(IncidentType.type_name)
            == data.type_name.lower(),
        )
    )

    if duplicate:
        raise ValueError(
            "This incident type already exists "
            "under the selected category."
        )

    incident_type = IncidentType(
        type_code=generate_type_code(db),
        category_id=data.category_id,
        type_name=data.type_name,
        description=data.description,
        default_priority=data.default_priority,
        expected_resolution_hours=(
            data.expected_resolution_hours
        ),
        is_active=True,
    )

    db.add(incident_type)

    try:
        db.commit()
        db.refresh(incident_type)

    except Exception:
        db.rollback()
        raise

    return get_incident_type(
        db=db,
        incident_type_id=incident_type.id,
    )


def get_incident_types(
    db: Session,
    search: str | None = None,
    category_id: int | None = None,
    priority: str | None = None,
    active_only: bool = False,
    skip: int = 0,
    limit: int = 100,
) -> list[IncidentType]:
    query = (
        select(IncidentType)
        .options(
            joinedload(IncidentType.category)
        )
    )

    if search:
        search_value = f"%{search.strip()}%"

        query = query.where(
            or_(
                IncidentType.type_code.ilike(
                    search_value
                ),
                IncidentType.type_name.ilike(
                    search_value
                ),
                IncidentType.description.ilike(
                    search_value
                ),
            )
        )

    if category_id is not None:
        query = query.where(
            IncidentType.category_id
            == category_id
        )

    if priority:
        query = query.where(
            IncidentType.default_priority
            == priority
        )

    if active_only:
        query = query.where(
            IncidentType.is_active.is_(True)
        )

    query = (
        query.order_by(
            IncidentType.type_name.asc()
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


def get_incident_type(
    db: Session,
    incident_type_id: int,
) -> IncidentType | None:
    query = (
        select(IncidentType)
        .options(
            joinedload(IncidentType.category)
        )
        .where(
            IncidentType.id
            == incident_type_id
        )
    )

    return (
        db.execute(query)
        .scalars()
        .unique()
        .one_or_none()
    )


def get_incident_type_by_code(
    db: Session,
    type_code: str,
) -> IncidentType | None:
    query = (
        select(IncidentType)
        .options(
            joinedload(IncidentType.category)
        )
        .where(
            IncidentType.type_code
            == type_code.strip().upper()
        )
    )

    return (
        db.execute(query)
        .scalars()
        .unique()
        .one_or_none()
    )


def get_incident_types_by_category(
    db: Session,
    category_id: int,
    active_only: bool = True,
) -> list[IncidentType]:
    query = (
        select(IncidentType)
        .options(
            joinedload(IncidentType.category)
        )
        .where(
            IncidentType.category_id
            == category_id
        )
    )

    if active_only:
        query = query.where(
            IncidentType.is_active.is_(True)
        )

    query = query.order_by(
        IncidentType.type_name.asc()
    )

    return list(
        db.execute(query)
        .scalars()
        .unique()
        .all()
    )


def update_incident_type(
    db: Session,
    incident_type: IncidentType,
    data: IncidentTypeUpdate,
) -> IncidentType:
    update_data = data.model_dump(
        exclude_unset=True
    )

    category_id = update_data.get(
        "category_id",
        incident_type.category_id,
    )

    if "category_id" in update_data:
        get_active_category(
            db=db,
            category_id=category_id,
        )

    type_name = update_data.get(
        "type_name",
        incident_type.type_name,
    )

    duplicate = db.scalar(
        select(IncidentType).where(
            IncidentType.category_id
            == category_id,
            func.lower(IncidentType.type_name)
            == type_name.lower(),
            IncidentType.id != incident_type.id,
        )
    )

    if duplicate:
        raise ValueError(
            "This incident type already exists "
            "under the selected category."
        )

    for field_name, value in update_data.items():
        setattr(
            incident_type,
            field_name,
            value,
        )

    try:
        db.commit()
        db.refresh(incident_type)

    except Exception:
        db.rollback()
        raise

    return get_incident_type(
        db=db,
        incident_type_id=incident_type.id,
    )


def soft_delete_incident_type(
    db: Session,
    incident_type: IncidentType,
) -> IncidentType:
    if not incident_type.is_active:
        raise ValueError(
            "Incident type is already inactive."
        )

    incident_type.is_active = False

    try:
        db.commit()
        db.refresh(incident_type)

    except Exception:
        db.rollback()
        raise

    return get_incident_type(
        db=db,
        incident_type_id=incident_type.id,
    )