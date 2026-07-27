from __future__ import annotations

import logging
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.models.incident_category import IncidentCategory
from app.models.service_mapping import ServiceMapping
from app.models.technician import Technician
from app.models.vendor import Vendor


# ============================================================
# LOGGING CONFIGURATION
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


# ============================================================
# EXPECTED COUNTS
# ============================================================

EXPECTED_GLOBAL_MAPPING_COUNT = 12


# ============================================================
# CATEGORY ASSIGNMENT CONFIGURATION
# ============================================================

CATEGORY_ASSIGNMENT_DATA = [
    {
        "category_code": "ELEC",
        "department": "Electrical",
        "sla_hours": 8,
        "priority_override": None,
    },
    {
        "category_code": "PLMB",
        "department": "Plumbing",
        "sla_hours": 6,
        "priority_override": None,
    },
    {
        "category_code": "HVAC",
        "department": "HVAC",
        "sla_hours": 8,
        "priority_override": None,
    },
    {
        "category_code": "CLNG",
        "department": "Cleaning",
        "sla_hours": 12,
        "priority_override": None,
    },
    {
        "category_code": "CARP",
        "department": "Carpentry",
        "sla_hours": 24,
        "priority_override": None,
    },
    {
        "category_code": "CIVL",
        "department": "Civil",
        "sla_hours": 24,
        "priority_override": None,
    },
    {
        "category_code": "PANT",
        "department": "Painting",
        "sla_hours": 48,
        "priority_override": None,
    },
    {
        "category_code": "SECU",
        "department": "Security",
        "sla_hours": 4,
        "priority_override": None,
    },
    {
        # Lift incidents are handled by the Electrical team
        # until a separate Lift department is introduced.
        "category_code": "LIFT",
        "department": "Electrical",
        "sla_hours": 2,
        "priority_override": "Emergency",
    },
    {
        # Fire-safety incidents are routed to Security.
        "category_code": "FIRE",
        "department": "Security",
        "sla_hours": 1,
        "priority_override": "Emergency",
    },
    {
        # Pest-control incidents are initially routed
        # through the Cleaning department.
        "category_code": "PEST",
        "department": "Cleaning",
        "sla_hours": 12,
        "priority_override": None,
    },
    {
        # General maintenance is handled by Civil.
        "category_code": "GENL",
        "department": "Civil",
        "sla_hours": 24,
        "priority_override": None,
    },
]


# ============================================================
# GENERAL HELPERS
# ============================================================

def build_mapping_code(
    category_code: str,
) -> str:
    """
    Generate a deterministic global mapping code.
    """

    return f"MAP-GLOBAL-{category_code}"


def normalize_text(
    value: str | None,
) -> str:
    """
    Normalize text for safe comparison.
    """

    return (value or "").strip().lower()


# ============================================================
# DATABASE LOOKUPS
# ============================================================

def get_active_categories(
    db: Session,
) -> dict[str, IncidentCategory]:
    """
    Return active categories indexed by category code.
    """

    categories = db.scalars(
        select(IncidentCategory)
        .where(
            IncidentCategory.is_active.is_(True)
        )
        .order_by(
            IncidentCategory.category_code
        )
    ).all()

    return {
        category.category_code: category
        for category in categories
    }


def get_active_vendors(
    db: Session,
) -> dict[int, Vendor]:
    """
    Return active vendors indexed by database ID.
    """

    vendors = db.scalars(
        select(Vendor)
        .where(
            Vendor.is_active.is_(True),
            Vendor.status == "Active",
        )
        .order_by(Vendor.vendor_code)
    ).all()

    return {
        vendor.id: vendor
        for vendor in vendors
    }


def get_existing_mappings(
    db: Session,
) -> dict[str, ServiceMapping]:
    """
    Return service mappings indexed by mapping code.
    """

    mappings = db.scalars(
        select(ServiceMapping)
        .order_by(ServiceMapping.mapping_code)
    ).all()

    return {
        mapping.mapping_code: mapping
        for mapping in mappings
    }


# ============================================================
# VENDOR SELECTION
# ============================================================

def select_vendor_for_department(
    db: Session,
    department: str,
) -> Vendor:
    """
    Select the best active vendor for a department.

    Selection order:

    1. Vendor with the most available active technicians.
    2. Lowest vendor code for deterministic tie-breaking.

    This prevents service mappings from pointing to vendors
    that do not have a matching technician.
    """

    today = date.today()

    technician_count = func.count(
        Technician.id
    ).label("available_count")

    result = db.execute(
        select(
            Vendor,
            technician_count,
        )
        .join(
            Technician,
            Technician.vendor_id == Vendor.id,
        )
        .where(
            Vendor.is_active.is_(True),
            Vendor.status == "Active",
            Technician.is_active.is_(True),
            Technician.active_status == "Active",
            Technician.availability == "Available",
            Technician.start_date <= today,
            (
                Technician.end_date.is_(None)
                | (Technician.end_date >= today)
            ),
            func.lower(
                Technician.department
            )
            == department.strip().lower(),
        )
        .group_by(Vendor.id)
        .order_by(
            technician_count.desc(),
            Vendor.vendor_code.asc(),
        )
        .limit(1)
    ).first()

    if result is None:
        raise RuntimeError(
            "Service mapping cannot be created because "
            "no active and available technician exists for "
            f"department {department!r}."
        )

    vendor, available_count = result

    logger.info(
        "Selected vendor %s for %s with %s "
        "available technicians.",
        vendor.vendor_code,
        department,
        available_count,
    )

    return vendor


# ============================================================
# SERVICE MAPPING SEEDER
# ============================================================

def seed_assignment_mappings(
    db: Session,
) -> list[ServiceMapping]:
    """
    Create one global service mapping for every category.

    Global mappings use building_id=None and therefore serve
    as the default mapping for all buildings.

    Existing seeded mappings are updated rather than duplicated.
    """

    logger.info(
        "Starting assignment mapping seed process..."
    )

    categories_by_code = get_active_categories(
        db
    )

    active_vendors_by_id = get_active_vendors(
        db
    )

    if not active_vendors_by_id:
        raise RuntimeError(
            "Assignment mapping seed failed because "
            "no active vendors were found."
        )

    existing_mappings = get_existing_mappings(
        db
    )

    created_count = 0
    updated_count = 0

    for mapping_data in CATEGORY_ASSIGNMENT_DATA:

        category_code = mapping_data[
            "category_code"
        ]

        department = mapping_data[
            "department"
        ]

        category = categories_by_code.get(
            category_code
        )

        if category is None:
            raise RuntimeError(
                "Assignment mapping seed failed because "
                f"category {category_code!r} was not found."
            )

        vendor = select_vendor_for_department(
            db=db,
            department=department,
        )

        mapping_code = build_mapping_code(
            category_code
        )

        existing_mapping = existing_mappings.get(
            mapping_code
        )

        remarks = (
            f"Default global automatic-assignment mapping "
            f"for {category.category_name}. "
            f"Routes incidents to the {department} department "
            f"under {vendor.vendor_name}."
        )

        if existing_mapping is None:

            service_mapping = ServiceMapping(
                mapping_code=mapping_code,
                category_id=category.id,
                vendor_id=vendor.id,
                building_id=None,
                department=department,
                sla_hours=mapping_data[
                    "sla_hours"
                ],
                auto_assign=True,
                priority_override=mapping_data[
                    "priority_override"
                ],
                remarks=remarks,
                is_active=True,
            )

            db.add(service_mapping)
            db.flush()

            existing_mappings[
                mapping_code
            ] = service_mapping

            created_count += 1

            logger.info(
                "Created mapping %s: %s → %s → %s",
                mapping_code,
                category.category_name,
                department,
                vendor.vendor_code,
            )

        else:

            changed = False

            expected_values = {
                "category_id": category.id,
                "vendor_id": vendor.id,
                "building_id": None,
                "department": department,
                "sla_hours": mapping_data[
                    "sla_hours"
                ],
                "auto_assign": True,
                "priority_override": mapping_data[
                    "priority_override"
                ],
                "remarks": remarks,
                "is_active": True,
            }

            for field_name, expected_value in (
                expected_values.items()
            ):
                current_value = getattr(
                    existing_mapping,
                    field_name,
                )

                if current_value != expected_value:
                    setattr(
                        existing_mapping,
                        field_name,
                        expected_value,
                    )

                    changed = True

            if changed:
                updated_count += 1

                logger.info(
                    "Updated mapping: %s",
                    mapping_code,
                )
            else:
                logger.info(
                    "Mapping already correct: %s",
                    mapping_code,
                )

    db.flush()

    logger.info(
        "Created %s assignment mappings.",
        created_count,
    )

    logger.info(
        "Updated %s assignment mappings.",
        updated_count,
    )

    seeded_mapping_codes = {
        build_mapping_code(
            item["category_code"]
        )
        for item in CATEGORY_ASSIGNMENT_DATA
    }

    mappings = db.scalars(
        select(ServiceMapping)
        .where(
            ServiceMapping.mapping_code.in_(
                seeded_mapping_codes
            )
        )
        .order_by(
            ServiceMapping.mapping_code
        )
    ).all()

    return list(mappings)


# ============================================================
# VALIDATION
# ============================================================

def validate_assignment_mappings(
    db: Session,
) -> None:
    """
    Validate global assignment mappings and technician coverage.
    """

    logger.info(
        "Starting assignment mapping validation..."
    )

    expected_mapping_codes = {
        build_mapping_code(
            item["category_code"]
        )
        for item in CATEGORY_ASSIGNMENT_DATA
    }

    mappings = list(
        db.scalars(
            select(ServiceMapping)
            .where(
                ServiceMapping.mapping_code.in_(
                    expected_mapping_codes
                )
            )
            .order_by(
                ServiceMapping.mapping_code
            )
        ).all()
    )

    if (
        len(mappings)
        != EXPECTED_GLOBAL_MAPPING_COUNT
    ):
        raise RuntimeError(
            "Assignment mapping validation failed. "
            f"Expected {EXPECTED_GLOBAL_MAPPING_COUNT} "
            f"global mappings, but found {len(mappings)}."
        )

    actual_mapping_codes = {
        mapping.mapping_code
        for mapping in mappings
    }

    missing_mapping_codes = (
        expected_mapping_codes
        - actual_mapping_codes
    )

    if missing_mapping_codes:
        raise RuntimeError(
            "Missing assignment mappings: "
            f"{sorted(missing_mapping_codes)}"
        )

    duplicate_category_ids = []

    category_id_counts: dict[int, int] = {}

    for mapping in mappings:
        category_id_counts[
            mapping.category_id
        ] = (
            category_id_counts.get(
                mapping.category_id,
                0,
            )
            + 1
        )

    for category_id, count in (
        category_id_counts.items()
    ):
        if count > 1:
            duplicate_category_ids.append(
                category_id
            )

    if duplicate_category_ids:
        raise RuntimeError(
            "Multiple global mappings were found for "
            "these category IDs: "
            f"{duplicate_category_ids}"
        )

    invalid_mappings = [
        mapping.mapping_code
        for mapping in mappings
        if (
            not mapping.is_active
            or not mapping.auto_assign
            or mapping.building_id is not None
        )
    ]

    if invalid_mappings:
        raise RuntimeError(
            "Inactive or invalid global mappings found: "
            f"{invalid_mappings}"
        )

    categories_by_id = {
        category.id: category
        for category in db.scalars(
            select(IncidentCategory)
        ).all()
    }

    vendors_by_id = {
        vendor.id: vendor
        for vendor in db.scalars(
            select(Vendor)
        ).all()
    }

    today = date.today()

    mapping_summary: list[str] = []

    for mapping in mappings:

        category = categories_by_id.get(
            mapping.category_id
        )

        vendor = vendors_by_id.get(
            mapping.vendor_id
        )

        if category is None:
            raise RuntimeError(
                f"{mapping.mapping_code} references "
                "a missing category."
            )

        if vendor is None:
            raise RuntimeError(
                f"{mapping.mapping_code} references "
                "a missing vendor."
            )

        if (
            not vendor.is_active
            or vendor.status != "Active"
        ):
            raise RuntimeError(
                f"{mapping.mapping_code} references "
                f"inactive vendor {vendor.vendor_code}."
            )

        available_technician_count = db.scalar(
            select(
                func.count(Technician.id)
            )
            .where(
                Technician.vendor_id
                == mapping.vendor_id,
                Technician.is_active.is_(True),
                Technician.active_status
                == "Active",
                Technician.availability
                == "Available",
                Technician.start_date <= today,
                (
                    Technician.end_date.is_(None)
                    | (
                        Technician.end_date
                        >= today
                    )
                ),
                func.lower(
                    Technician.department
                )
                == normalize_text(
                    mapping.department
                ),
            )
        ) or 0

        if available_technician_count == 0:
            raise RuntimeError(
                f"{mapping.mapping_code} has no available "
                f"{mapping.department} technician under "
                f"vendor {vendor.vendor_code}."
            )

        mapping_summary.append(
            (
                f"{category.category_code} → "
                f"{mapping.department} → "
                f"{vendor.vendor_code} "
                f"({available_technician_count} available)"
            )
        )

    logger.info(
        "Assignment mapping validation completed "
        "successfully."
    )

    for summary_line in mapping_summary:
        logger.info(
            "%s",
            summary_line,
        )


# ============================================================
# SUMMARY
# ============================================================

def print_assignment_mapping_summary(
    db: Session,
) -> None:
    """
    Print the seeded global mapping summary.
    """

    mapping_codes = [
        build_mapping_code(
            item["category_code"]
        )
        for item in CATEGORY_ASSIGNMENT_DATA
    ]

    mappings = list(
        db.scalars(
            select(ServiceMapping)
            .where(
                ServiceMapping.mapping_code.in_(
                    mapping_codes
                )
            )
            .order_by(
                ServiceMapping.mapping_code
            )
        ).all()
    )

    logger.info("")
    logger.info("=" * 70)
    logger.info("ASSIGNMENT MAPPING SEED SUMMARY")
    logger.info("=" * 70)

    logger.info(
        "Global Service Mappings : %s",
        len(mappings),
    )

    logger.info("")

    for mapping in mappings:
        category_name = (
            mapping.category.category_name
            if mapping.category
            else "Unknown Category"
        )

        vendor_code = (
            mapping.vendor.vendor_code
            if mapping.vendor
            else "Unknown Vendor"
        )

        logger.info(
            "%-20s | %-12s | %-8s | SLA: %s hrs",
            category_name,
            mapping.department,
            vendor_code,
            mapping.sla_hours,
        )

    logger.info("=" * 70)


# ============================================================
# COMPLETE SEEDER
# ============================================================

def run_assignment_mapping_seed() -> None:
    """
    Seed and validate automatic-assignment mappings.
    """

    logger.info("")
    logger.info("=" * 70)
    logger.info(
        "TENANTCARE ASSIGNMENT MAPPING SEEDER"
    )
    logger.info("=" * 70)

    db: Session = SessionLocal()

    try:

        logger.info(
            "Starting database transaction..."
        )

        seed_assignment_mappings(db)

        validate_assignment_mappings(db)

        db.commit()

        logger.info(
            "Database transaction committed."
        )

        print_assignment_mapping_summary(db)

    except Exception:

        db.rollback()

        logger.exception(
            "Assignment Mapping Seeder Failed"
        )

        raise

    finally:

        db.close()

        logger.info(
            "Database session closed."
        )


# ============================================================
# MAIN
# ============================================================

def main() -> None:
    """
    Seeder entry point.
    """

    logger.info("")
    logger.info("=" * 70)
    logger.info(
        "TenantCare Enterprise Database Seeder"
    )
    logger.info(
        "Module : Assignment Mapping Seeder"
    )
    logger.info("=" * 70)

    run_assignment_mapping_seed()

    logger.info("")
    logger.info("=" * 70)
    logger.info(
        "Assignment Mapping Seeder Finished Successfully"
    )
    logger.info("=" * 70)


if __name__ == "__main__":
    main()