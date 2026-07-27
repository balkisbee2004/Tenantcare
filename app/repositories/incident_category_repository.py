from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.incident_category import IncidentCategory
from app.schemas.incident_category import (
    IncidentCategoryCreate,
    IncidentCategoryUpdate,
)


def generate_category_code(db: Session) -> str:
    latest_id = db.scalar(
        select(func.max(IncidentCategory.id))
    )

    next_number = (latest_id or 0) + 1

    return f"CAT-{next_number:03d}"


def create_incident_category(
    db: Session,
    data: IncidentCategoryCreate,
) -> IncidentCategory:
    existing = db.scalar(
        select(IncidentCategory).where(
            func.lower(IncidentCategory.category_name)
            == data.category_name.lower()
        )
    )

    if existing:
        raise ValueError(
            "An incident category with this name already exists."
        )

    category = IncidentCategory(
        category_code=generate_category_code(db),
        category_name=data.category_name,
        description=data.description,
        default_priority=data.default_priority,
        is_active=True,
    )

    db.add(category)
    db.commit()
    db.refresh(category)

    return category


def get_incident_categories(
    db: Session,
    search: str | None = None,
    active_only: bool = False,
    skip: int = 0,
    limit: int = 100,
) -> list[IncidentCategory]:
    query = select(IncidentCategory)

    if search:
        search_value = f"%{search.strip()}%"

        query = query.where(
            or_(
                IncidentCategory.category_code.ilike(
                    search_value
                ),
                IncidentCategory.category_name.ilike(
                    search_value
                ),
                IncidentCategory.description.ilike(
                    search_value
                ),
            )
        )

    if active_only:
        query = query.where(
            IncidentCategory.is_active.is_(True)
        )

    query = (
        query.order_by(
            IncidentCategory.category_name.asc()
        )
        .offset(skip)
        .limit(limit)
    )

    return list(db.scalars(query).all())


def get_incident_category(
    db: Session,
    category_id: int,
) -> IncidentCategory | None:
    return db.get(
        IncidentCategory,
        category_id,
    )


def get_incident_category_by_code(
    db: Session,
    category_code: str,
) -> IncidentCategory | None:
    return db.scalar(
        select(IncidentCategory).where(
            IncidentCategory.category_code
            == category_code.strip().upper()
        )
    )


def update_incident_category(
    db: Session,
    category: IncidentCategory,
    data: IncidentCategoryUpdate,
) -> IncidentCategory:
    update_data = data.model_dump(
        exclude_unset=True
    )

    new_name = update_data.get("category_name")

    if new_name:
        duplicate = db.scalar(
            select(IncidentCategory).where(
                func.lower(
                    IncidentCategory.category_name
                )
                == new_name.lower(),
                IncidentCategory.id != category.id,
            )
        )

        if duplicate:
            raise ValueError(
                "An incident category with this name already exists."
            )

    for field_name, value in update_data.items():
        setattr(category, field_name, value)

    db.commit()
    db.refresh(category)

    return category


def soft_delete_incident_category(
    db: Session,
    category: IncidentCategory,
) -> IncidentCategory:
    if not category.is_active:
        raise ValueError(
            "Incident category is already inactive."
        )

    category.is_active = False

    db.commit()
    db.refresh(category)

    return category