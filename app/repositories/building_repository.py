from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.building import Building
from app.schemas.building import BuildingCreate, BuildingUpdate
from app.services.code_generator import generate_code


def create_building(
    db: Session,
    building_data: BuildingCreate,
) -> Building:
    existing_building = db.execute(
        select(Building).where(
            func.lower(Building.building_name)
            == building_data.building_name.strip().lower()
        )
    ).scalar_one_or_none()

    if existing_building:
        raise ValueError("Building name already exists.")

    building = Building(
        building_code=generate_code(
            db=db,
            model=Building,
            code_column=Building.building_code,
            prefix="BLD",
        ),
        building_name=building_data.building_name.strip(),
        address=building_data.address,
        city=building_data.city,
        area=building_data.area,
        is_active=building_data.is_active,
    )

    db.add(building)
    db.commit()
    db.refresh(building)

    return building


def get_building(
    db: Session,
    building_id: int,
) -> Building | None:
    return db.get(Building, building_id)


def get_buildings(
    db: Session,
    search: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[Building]:
    query = select(Building)

    if search:
        search_value = f"%{search.strip()}%"

        query = query.where(
            or_(
                Building.building_code.ilike(search_value),
                Building.building_name.ilike(search_value),
                Building.city.ilike(search_value),
                Building.area.ilike(search_value),
            )
        )

    query = query.order_by(Building.id.desc()).offset(skip).limit(limit)

    return list(db.execute(query).scalars().all())


def update_building(
    db: Session,
    building: Building,
    building_data: BuildingUpdate,
) -> Building:
    update_values = building_data.model_dump(exclude_unset=True)

    if "building_name" in update_values:
        name = update_values["building_name"].strip()

        duplicate = db.execute(
            select(Building).where(
                func.lower(Building.building_name) == name.lower(),
                Building.id != building.id,
            )
        ).scalar_one_or_none()

        if duplicate:
            raise ValueError("Building name already exists.")

        update_values["building_name"] = name

    for field, value in update_values.items():
        setattr(building, field, value)

    db.commit()
    db.refresh(building)

    return building


def deactivate_building(
    db: Session,
    building: Building,
) -> Building:
    building.is_active = False

    db.commit()
    db.refresh(building)

    return building