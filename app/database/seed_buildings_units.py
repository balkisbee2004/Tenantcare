from __future__ import annotations

import logging
import random
from collections.abc import Sequence

from faker import Faker
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.models.building import Building
from app.models.unit import Unit


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)

fake = Faker("en_US")
Faker.seed(2026)
random.seed(2026)


TOTAL_BUILDINGS = 25
UNITS_PER_BUILDING = 24
TOTAL_UNITS = TOTAL_BUILDINGS * UNITS_PER_BUILDING


DUBAI_LOCATIONS: list[tuple[str, str]] = [
    ("Dubai", "Business Bay"),
    ("Dubai", "Dubai Marina"),
    ("Dubai", "Jumeirah Lake Towers"),
    ("Dubai", "Downtown Dubai"),
    ("Dubai", "Al Barsha"),
    ("Dubai", "Deira"),
    ("Dubai", "Bur Dubai"),
    ("Dubai", "Dubai Silicon Oasis"),
    ("Dubai", "Jumeirah Village Circle"),
    ("Dubai", "Jumeirah Village Triangle"),
    ("Dubai", "International City"),
    ("Dubai", "Dubai Sports City"),
    ("Dubai", "Discovery Gardens"),
    ("Dubai", "Dubai Investment Park"),
    ("Dubai", "Al Nahda"),
    ("Dubai", "Al Qusais"),
    ("Dubai", "Mirdif"),
    ("Dubai", "Dubai Hills Estate"),
    ("Dubai", "Arabian Ranches"),
    ("Dubai", "Palm Jumeirah"),
    ("Dubai", "Dubai Creek Harbour"),
    ("Dubai", "Dubai Production City"),
    ("Dubai", "Motor City"),
    ("Dubai", "Dubai South"),
    ("Dubai", "Al Furjan"),
]


BUILDING_NAME_PREFIXES: list[str] = [
    "Palm",
    "Marina",
    "Crescent",
    "Royal",
    "Golden",
    "Emerald",
    "Sapphire",
    "Pearl",
    "Sunrise",
    "Skyline",
    "Oasis",
    "Horizon",
    "Grand",
    "Elite",
    "Prestige",
    "Harbour",
    "Maple",
    "Cedar",
    "Crystal",
    "Lakeview",
    "Parkview",
    "Urban",
    "Serene",
    "Azure",
    "Imperial",
]


BUILDING_NAME_SUFFIXES: list[str] = [
    "Residency",
    "Tower",
    "Heights",
    "Residence",
    "Apartments",
    "Plaza",
    "Court",
    "Gardens",
    "Suites",
    "Terrace",
]


UNIT_TYPES: Sequence[str] = (
    "Studio",
    "1BHK",
    "2BHK",
    "3BHK",
)


def build_building_name(index: int) -> str:
    prefix = BUILDING_NAME_PREFIXES[index - 1]
    suffix = BUILDING_NAME_SUFFIXES[(index - 1) % len(BUILDING_NAME_SUFFIXES)]
    return f"{prefix} {suffix}"


def build_address(building_name: str, area: str) -> str:
    street_number = random.randint(1, 250)
    road_number = random.randint(1, 99)

    return (
        f"{building_name}, Plot {street_number}, "
        f"Road {road_number}, {area}, Dubai, UAE"
    )


def get_existing_building_codes(db: Session) -> set[str]:
    result = db.scalars(
        select(Building.building_code)
    ).all()

    return set(result)

def get_existing_units(db: Session) -> set[tuple[int, str, str]]:
    rows = db.execute(
        select(
            Unit.building_id,
            Unit.floor,
            Unit.unit_number,
        )
    ).all()

    return {
        (building_id, floor, unit_number)
        for building_id, floor, unit_number in rows
    }

def seed_buildings(db: Session) -> list[Building]:
    existing_codes = get_existing_building_codes(db)
    buildings_to_create: list[Building] = []

    for index in range(1, TOTAL_BUILDINGS + 1):
        building_code = f"BLD-{index:03d}"

        if building_code in existing_codes:
            continue

        city, area = DUBAI_LOCATIONS[index - 1]
        building_name = build_building_name(index)

        building = Building(
            building_code=building_code,
            building_name=building_name,
            address=build_address(building_name, area),
            city=city,
            area=area,
            is_active=True,
        )

        buildings_to_create.append(building)

    if buildings_to_create:
        db.add_all(buildings_to_create)
        db.flush()

        logger.info(
            "Created %s new buildings.",
            len(buildings_to_create),
        )
    else:
        logger.info("All 25 buildings already exist.")

    buildings = db.scalars(
        select(Building)
        .where(
            Building.building_code.in_(
                [f"BLD-{index:03d}" for index in range(1, TOTAL_BUILDINGS + 1)]
            )
        )
        .order_by(Building.building_code)
    ).all()

    if len(buildings) != TOTAL_BUILDINGS:
        raise RuntimeError(
            f"Expected {TOTAL_BUILDINGS} buildings, "
            f"but found {len(buildings)}."
        )

    return list(buildings)


def get_unit_type(unit_position: int) -> str:
    unit_type_pattern = {
        1: "Studio",
        2: "1BHK",
        3: "2BHK",
        4: "3BHK",
    }

    return unit_type_pattern[unit_position]


def seed_units(
    db: Session,
    buildings: Sequence[Building],
) -> list[Unit]:
    existing_units = get_existing_units(db)
    units_to_create: list[Unit] = []

    global_unit_index = 1

    for building in buildings:
        for floor_number in range(1, 7):
            for unit_position in range(1, 5):
                unit_code = f"UNT-{global_unit_index:04d}"
                unit_number = f"{floor_number}{unit_position:02d}"
                unit_key = (
                    building.id,
                    str(floor_number),
                    unit_number,
                )
                if unit_key not in existing_units:
                    unit = Unit(
                        unit_code=unit_code,
                        building_id=building.id,
                        floor=str(floor_number),
                        unit_number=unit_number,
                        unit_type=get_unit_type(unit_position),
                        occupancy_status="Vacant",
                        is_active=True,
                    )

                    units_to_create.append(unit)
                    existing_units.add(unit_key)

                global_unit_index += 1

    if units_to_create:
        db.add_all(units_to_create)
        db.flush()

        logger.info(
            "Created %s new units.",
            len(units_to_create),
        )
    else:
        logger.info("All 600 units already exist.")

    units = db.scalars(
        select(Unit)
        .where(
            Unit.unit_code.in_(
                [f"UNT-{index:04d}" for index in range(1, TOTAL_UNITS + 1)]
            )
        )
        .order_by(Unit.unit_code)
    ).all()

    if len(units) != TOTAL_UNITS:
        raise RuntimeError(
            f"Expected {TOTAL_UNITS} units, "
            f"but found {len(units)}."
        )

    return list(units)


def print_summary(
    buildings: Sequence[Building],
    units: Sequence[Unit],
) -> None:
    logger.info("=" * 60)
    logger.info("BUILDING AND UNIT SEED SUMMARY")
    logger.info("=" * 60)
    logger.info("Buildings available : %s", len(buildings))
    logger.info("Units available     : %s", len(units))
    logger.info("Units per building  : %s", UNITS_PER_BUILDING)
    logger.info("=" * 60)


def run_seed() -> None:
    db = SessionLocal()

    try:
        logger.info("Starting building and unit seed process...")

        buildings = seed_buildings(db)
        units = seed_units(db, buildings)

        db.commit()

        print_summary(
            buildings=buildings,
            units=units,
        )

        logger.info(
            "Building and unit seed process completed successfully."
        )

    except SQLAlchemyError as exc:
        db.rollback()

        logger.exception(
            "Database error while seeding buildings and units: %s",
            exc,
        )

        raise

    except Exception as exc:
        db.rollback()

        logger.exception(
            "Unexpected error while seeding buildings and units: %s",
            exc,
        )

        raise

    finally:
        db.close()


if __name__ == "__main__":
    run_seed()