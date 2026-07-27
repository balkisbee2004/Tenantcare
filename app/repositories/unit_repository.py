from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.building import Building
from app.models.unit import Unit
from app.schemas.unit import UnitCreate, UnitUpdate
from app.services.code_generator import generate_code


def get_building_or_none(
    db: Session,
    building_id: int,
) -> Building | None:
    return db.get(Building, building_id)


def get_unit(
    db: Session,
    unit_id: int,
) -> Unit | None:
    query = (
        select(Unit)
        .options(joinedload(Unit.building))
        .where(Unit.id == unit_id)
    )

    return db.execute(query).scalar_one_or_none()


def get_unit_by_location(
    db: Session,
    building_id: int,
    floor: str,
    unit_number: str,
    exclude_unit_id: int | None = None,
) -> Unit | None:
    query = select(Unit).where(
        Unit.building_id == building_id,
        func.lower(Unit.floor) == floor.strip().lower(),
        func.lower(Unit.unit_number)
        == unit_number.strip().lower(),
    )

    if exclude_unit_id is not None:
        query = query.where(Unit.id != exclude_unit_id)

    return db.execute(query).scalar_one_or_none()


def create_unit(
    db: Session,
    unit_data: UnitCreate,
) -> Unit:
    building = get_building_or_none(
        db,
        unit_data.building_id,
    )

    if building is None:
        raise ValueError("Selected building does not exist.")

    if not building.is_active:
        raise ValueError("Selected building is inactive.")

    duplicate_unit = get_unit_by_location(
        db=db,
        building_id=unit_data.building_id,
        floor=unit_data.floor,
        unit_number=unit_data.unit_number,
    )

    if duplicate_unit is not None:
        raise ValueError(
            "This unit already exists on the selected floor "
            "and building."
        )

    unit = Unit(
        unit_code=generate_code(
            db=db,
            model=Unit,
            code_column=Unit.unit_code,
            prefix="UNT",
        ),
        building_id=unit_data.building_id,
        floor=unit_data.floor.strip(),
        unit_number=unit_data.unit_number.strip(),
        unit_type=unit_data.unit_type,
        occupancy_status=unit_data.occupancy_status,
        is_active=unit_data.is_active,
    )

    db.add(unit)
    db.commit()
    db.refresh(unit)

    return get_unit(db, unit.id)


def get_units(
    db: Session,
    search: str | None = None,
    building_id: int | None = None,
    unit_type: str | None = None,
    occupancy_status: str | None = None,
    is_active: bool | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[Unit]:
    query = (
        select(Unit)
        .options(joinedload(Unit.building))
        .join(Building)
    )

    if search:
        search_value = f"%{search.strip()}%"

        query = query.where(
            or_(
                Unit.unit_code.ilike(search_value),
                Unit.floor.ilike(search_value),
                Unit.unit_number.ilike(search_value),
                Unit.unit_type.ilike(search_value),
                Unit.occupancy_status.ilike(search_value),
                Building.building_code.ilike(search_value),
                Building.building_name.ilike(search_value),
            )
        )

    if building_id is not None:
        query = query.where(
            Unit.building_id == building_id
        )

    if unit_type:
        query = query.where(
            func.lower(Unit.unit_type)
            == unit_type.strip().lower()
        )

    if occupancy_status:
        query = query.where(
            func.lower(Unit.occupancy_status)
            == occupancy_status.strip().lower()
        )

    if is_active is not None:
        query = query.where(Unit.is_active == is_active)

    query = (
        query.order_by(
            Building.building_name.asc(),
            Unit.floor.asc(),
            Unit.unit_number.asc(),
        )
        .offset(skip)
        .limit(limit)
    )

    return list(db.execute(query).scalars().unique().all())


def update_unit(
    db: Session,
    unit: Unit,
    unit_data: UnitUpdate,
) -> Unit:
    update_values = unit_data.model_dump(
        exclude_unset=True
    )

    new_building_id = update_values.get(
        "building_id",
        unit.building_id,
    )

    new_floor = update_values.get(
        "floor",
        unit.floor,
    )

    new_unit_number = update_values.get(
        "unit_number",
        unit.unit_number,
    )

    building = get_building_or_none(
        db,
        new_building_id,
    )

    if building is None:
        raise ValueError("Selected building does not exist.")

    if not building.is_active:
        raise ValueError("Selected building is inactive.")

    duplicate_unit = get_unit_by_location(
        db=db,
        building_id=new_building_id,
        floor=new_floor,
        unit_number=new_unit_number,
        exclude_unit_id=unit.id,
    )

    if duplicate_unit is not None:
        raise ValueError(
            "Another unit already exists with the same "
            "building, floor, and unit number."
        )

    if "floor" in update_values:
        update_values["floor"] = (
            update_values["floor"].strip()
        )

    if "unit_number" in update_values:
        update_values["unit_number"] = (
            update_values["unit_number"].strip()
        )

    for field, value in update_values.items():
        setattr(unit, field, value)

    db.commit()
    db.refresh(unit)

    return get_unit(db, unit.id)


def deactivate_unit(
    db: Session,
    unit: Unit,
) -> Unit:
    unit.is_active = False

    db.commit()
    db.refresh(unit)

    return get_unit(db, unit.id)