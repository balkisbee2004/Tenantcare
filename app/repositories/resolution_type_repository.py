from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.resolution_type import ResolutionType
from app.schemas.resolution_type import (
    ResolutionTypeCreate,
    ResolutionTypeUpdate,
)


def generate_resolution_type_code(
    db: Session,
) -> str:
    latest_id = db.scalar(
        select(func.max(ResolutionType.id))
    )

    next_number = (latest_id or 0) + 1

    return f"RES-{next_number:03d}"


def create_resolution_type(
    db: Session,
    data: ResolutionTypeCreate,
) -> ResolutionType:
    duplicate = db.scalar(
        select(ResolutionType).where(
            func.lower(
                ResolutionType.resolution_name
            )
            == data.resolution_name.lower()
        )
    )

    if duplicate:
        raise ValueError(
            "A resolution type with this name already exists."
        )

    resolution_type = ResolutionType(
        resolution_code=generate_resolution_type_code(
            db
        ),
        resolution_name=data.resolution_name,
        description=data.description,
        is_active=True,
    )

    db.add(resolution_type)
    db.commit()
    db.refresh(resolution_type)

    return resolution_type


def get_resolution_types(
    db: Session,
    search: str | None = None,
    active_only: bool = False,
    skip: int = 0,
    limit: int = 100,
) -> list[ResolutionType]:
    query = select(ResolutionType)

    if search:
        search_value = f"%{search.strip()}%"

        query = query.where(
            or_(
                ResolutionType.resolution_code.ilike(
                    search_value
                ),
                ResolutionType.resolution_name.ilike(
                    search_value
                ),
                ResolutionType.description.ilike(
                    search_value
                ),
            )
        )

    if active_only:
        query = query.where(
            ResolutionType.is_active.is_(True)
        )

    query = (
        query.order_by(
            ResolutionType.resolution_name.asc()
        )
        .offset(skip)
        .limit(limit)
    )

    return list(
        db.scalars(query).all()
    )


def get_resolution_type(
    db: Session,
    resolution_type_id: int,
) -> ResolutionType | None:
    return db.get(
        ResolutionType,
        resolution_type_id,
    )


def get_resolution_type_by_code(
    db: Session,
    resolution_code: str,
) -> ResolutionType | None:
    return db.scalar(
        select(ResolutionType).where(
            ResolutionType.resolution_code
            == resolution_code.strip().upper()
        )
    )


def update_resolution_type(
    db: Session,
    resolution_type: ResolutionType,
    data: ResolutionTypeUpdate,
) -> ResolutionType:
    update_data = data.model_dump(
        exclude_unset=True
    )

    new_name = update_data.get(
        "resolution_name"
    )

    if new_name:
        duplicate = db.scalar(
            select(ResolutionType).where(
                func.lower(
                    ResolutionType.resolution_name
                )
                == new_name.lower(),
                ResolutionType.id
                != resolution_type.id,
            )
        )

        if duplicate:
            raise ValueError(
                "A resolution type with this name already exists."
            )

    for field_name, value in update_data.items():
        setattr(
            resolution_type,
            field_name,
            value,
        )

    db.commit()
    db.refresh(resolution_type)

    return resolution_type


def deactivate_resolution_type(
    db: Session,
    resolution_type: ResolutionType,
) -> ResolutionType:
    if not resolution_type.is_active:
        raise ValueError(
            "Resolution type is already inactive."
        )

    resolution_type.is_active = False

    db.commit()
    db.refresh(resolution_type)

    return resolution_type