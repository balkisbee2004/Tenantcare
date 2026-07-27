from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.models.incident_category import IncidentCategory
from app.models.incident_type import IncidentType
from app.models.resolution_type import ResolutionType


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

EXPECTED_CATEGORY_COUNT = 12
EXPECTED_INCIDENT_TYPE_COUNT = 48
EXPECTED_RESOLUTION_TYPE_COUNT = 12


# ============================================================
# CATEGORY AND INCIDENT TYPE DATA
# ============================================================

CATEGORY_DATA = [
    {
        "category_code": "ELEC",
        "category_name": "Electrical",
        "description": (
            "Electrical power, lighting, sockets, switches "
            "and distribution-related incidents."
        ),
        "default_priority": "High",
        "types": [
            {
                "type_code": "ELEC-01",
                "type_name": "Power Failure",
                "default_priority": "High",
                "expected_resolution_hours": 4,
            },
            {
                "type_code": "ELEC-02",
                "type_name": "Light Not Working",
                "default_priority": "Medium",
                "expected_resolution_hours": 12,
            },
            {
                "type_code": "ELEC-03",
                "type_name": "Socket Fault",
                "default_priority": "High",
                "expected_resolution_hours": 8,
            },
            {
                "type_code": "ELEC-04",
                "type_name": "Circuit Breaker Trip",
                "default_priority": "High",
                "expected_resolution_hours": 4,
            },
        ],
    },
    {
        "category_code": "PLMB",
        "category_name": "Plumbing",
        "description": (
            "Water supply, leakage, drainage and sanitary "
            "plumbing-related incidents."
        ),
        "default_priority": "High",
        "types": [
            {
                "type_code": "PLMB-01",
                "type_name": "Water Leakage",
                "default_priority": "High",
                "expected_resolution_hours": 4,
            },
            {
                "type_code": "PLMB-02",
                "type_name": "Pipe Burst",
                "default_priority": "Emergency",
                "expected_resolution_hours": 2,
            },
            {
                "type_code": "PLMB-03",
                "type_name": "Drain Blockage",
                "default_priority": "High",
                "expected_resolution_hours": 6,
            },
            {
                "type_code": "PLMB-04",
                "type_name": "Low Water Pressure",
                "default_priority": "Medium",
                "expected_resolution_hours": 12,
            },
        ],
    },
    {
        "category_code": "HVAC",
        "category_name": "HVAC",
        "description": (
            "Air conditioning, ventilation, cooling and "
            "temperature-control incidents."
        ),
        "default_priority": "High",
        "types": [
            {
                "type_code": "HVAC-01",
                "type_name": "AC Not Cooling",
                "default_priority": "High",
                "expected_resolution_hours": 6,
            },
            {
                "type_code": "HVAC-02",
                "type_name": "AC Water Dripping",
                "default_priority": "High",
                "expected_resolution_hours": 6,
            },
            {
                "type_code": "HVAC-03",
                "type_name": "Thermostat Fault",
                "default_priority": "Medium",
                "expected_resolution_hours": 12,
            },
            {
                "type_code": "HVAC-04",
                "type_name": "Abnormal AC Noise",
                "default_priority": "Medium",
                "expected_resolution_hours": 12,
            },
        ],
    },
    {
        "category_code": "CLNG",
        "category_name": "Cleaning",
        "description": (
            "Cleaning, hygiene, waste collection and "
            "housekeeping-related incidents."
        ),
        "default_priority": "Medium",
        "types": [
            {
                "type_code": "CLNG-01",
                "type_name": "Common Area Cleaning",
                "default_priority": "Medium",
                "expected_resolution_hours": 12,
            },
            {
                "type_code": "CLNG-02",
                "type_name": "Waste Collection Delay",
                "default_priority": "Medium",
                "expected_resolution_hours": 8,
            },
            {
                "type_code": "CLNG-03",
                "type_name": "Deep Cleaning Request",
                "default_priority": "Low",
                "expected_resolution_hours": 48,
            },
            {
                "type_code": "CLNG-04",
                "type_name": "Spillage Cleanup",
                "default_priority": "High",
                "expected_resolution_hours": 4,
            },
        ],
    },
    {
        "category_code": "CARP",
        "category_name": "Carpentry",
        "description": (
            "Door, cabinet, furniture and wooden fixture "
            "repair incidents."
        ),
        "default_priority": "Medium",
        "types": [
            {
                "type_code": "CARP-01",
                "type_name": "Door Lock Fault",
                "default_priority": "High",
                "expected_resolution_hours": 8,
            },
            {
                "type_code": "CARP-02",
                "type_name": "Cabinet Hinge Broken",
                "default_priority": "Low",
                "expected_resolution_hours": 48,
            },
            {
                "type_code": "CARP-03",
                "type_name": "Door Alignment Issue",
                "default_priority": "Medium",
                "expected_resolution_hours": 24,
            },
            {
                "type_code": "CARP-04",
                "type_name": "Wooden Fixture Damage",
                "default_priority": "Low",
                "expected_resolution_hours": 72,
            },
        ],
    },
    {
        "category_code": "CIVL",
        "category_name": "Civil",
        "description": (
            "Structural, masonry, ceiling, wall and flooring "
            "maintenance incidents."
        ),
        "default_priority": "Medium",
        "types": [
            {
                "type_code": "CIVL-01",
                "type_name": "Wall Crack",
                "default_priority": "Medium",
                "expected_resolution_hours": 48,
            },
            {
                "type_code": "CIVL-02",
                "type_name": "Ceiling Damage",
                "default_priority": "High",
                "expected_resolution_hours": 24,
            },
            {
                "type_code": "CIVL-03",
                "type_name": "Tile Damage",
                "default_priority": "Low",
                "expected_resolution_hours": 72,
            },
            {
                "type_code": "CIVL-04",
                "type_name": "Water Seepage",
                "default_priority": "High",
                "expected_resolution_hours": 24,
            },
        ],
    },
    {
        "category_code": "PANT",
        "category_name": "Painting",
        "description": (
            "Interior and exterior painting and surface "
            "finish incidents."
        ),
        "default_priority": "Low",
        "types": [
            {
                "type_code": "PANT-01",
                "type_name": "Paint Peeling",
                "default_priority": "Low",
                "expected_resolution_hours": 72,
            },
            {
                "type_code": "PANT-02",
                "type_name": "Water Stain Repainting",
                "default_priority": "Medium",
                "expected_resolution_hours": 48,
            },
            {
                "type_code": "PANT-03",
                "type_name": "Common Area Touch-Up",
                "default_priority": "Low",
                "expected_resolution_hours": 96,
            },
            {
                "type_code": "PANT-04",
                "type_name": "Exterior Paint Damage",
                "default_priority": "Medium",
                "expected_resolution_hours": 72,
            },
        ],
    },
    {
        "category_code": "SECU",
        "category_name": "Security",
        "description": (
            "Access control, surveillance, intercom and "
            "security-related incidents."
        ),
        "default_priority": "High",
        "types": [
            {
                "type_code": "SECU-01",
                "type_name": "Access Card Failure",
                "default_priority": "Medium",
                "expected_resolution_hours": 8,
            },
            {
                "type_code": "SECU-02",
                "type_name": "CCTV Camera Offline",
                "default_priority": "High",
                "expected_resolution_hours": 4,
            },
            {
                "type_code": "SECU-03",
                "type_name": "Unauthorized Access Concern",
                "default_priority": "Emergency",
                "expected_resolution_hours": 1,
            },
            {
                "type_code": "SECU-04",
                "type_name": "Intercom Not Working",
                "default_priority": "Medium",
                "expected_resolution_hours": 12,
            },
        ],
    },
    {
        "category_code": "LIFT",
        "category_name": "Lift",
        "description": (
            "Elevator operation, passenger safety and "
            "lift equipment incidents."
        ),
        "default_priority": "Emergency",
        "types": [
            {
                "type_code": "LIFT-01",
                "type_name": "Lift Stuck",
                "default_priority": "Emergency",
                "expected_resolution_hours": 1,
            },
            {
                "type_code": "LIFT-02",
                "type_name": "Lift Door Not Closing",
                "default_priority": "High",
                "expected_resolution_hours": 3,
            },
            {
                "type_code": "LIFT-03",
                "type_name": "Lift Not Responding",
                "default_priority": "High",
                "expected_resolution_hours": 3,
            },
            {
                "type_code": "LIFT-04",
                "type_name": "Abnormal Lift Noise",
                "default_priority": "High",
                "expected_resolution_hours": 6,
            },
        ],
    },
    {
        "category_code": "FIRE",
        "category_name": "Fire Safety",
        "description": (
            "Fire alarm, smoke detector, extinguisher and "
            "emergency safety-system incidents."
        ),
        "default_priority": "Emergency",
        "types": [
            {
                "type_code": "FIRE-01",
                "type_name": "Fire Alarm Fault",
                "default_priority": "Emergency",
                "expected_resolution_hours": 1,
            },
            {
                "type_code": "FIRE-02",
                "type_name": "Smoke Detector Alert",
                "default_priority": "Emergency",
                "expected_resolution_hours": 1,
            },
            {
                "type_code": "FIRE-03",
                "type_name": "Extinguisher Replacement",
                "default_priority": "High",
                "expected_resolution_hours": 12,
            },
            {
                "type_code": "FIRE-04",
                "type_name": "Emergency Light Fault",
                "default_priority": "High",
                "expected_resolution_hours": 6,
            },
        ],
    },
    {
        "category_code": "PEST",
        "category_name": "Pest Control",
        "description": (
            "Pest infestation and preventive pest-control "
            "service incidents."
        ),
        "default_priority": "Medium",
        "types": [
            {
                "type_code": "PEST-01",
                "type_name": "Cockroach Infestation",
                "default_priority": "High",
                "expected_resolution_hours": 8,
            },
            {
                "type_code": "PEST-02",
                "type_name": "Rodent Sighting",
                "default_priority": "High",
                "expected_resolution_hours": 6,
            },
            {
                "type_code": "PEST-03",
                "type_name": "Ant Infestation",
                "default_priority": "Medium",
                "expected_resolution_hours": 12,
            },
            {
                "type_code": "PEST-04",
                "type_name": "Preventive Treatment",
                "default_priority": "Low",
                "expected_resolution_hours": 72,
            },
        ],
    },
    {
        "category_code": "GENL",
        "category_name": "General Maintenance",
        "description": (
            "General maintenance requests that do not fall "
            "under another specialist category."
        ),
        "default_priority": "Medium",
        "types": [
            {
                "type_code": "GENL-01",
                "type_name": "General Inspection",
                "default_priority": "Low",
                "expected_resolution_hours": 48,
            },
            {
                "type_code": "GENL-02",
                "type_name": "Minor Repair Request",
                "default_priority": "Medium",
                "expected_resolution_hours": 24,
            },
            {
                "type_code": "GENL-03",
                "type_name": "Common Area Damage",
                "default_priority": "Medium",
                "expected_resolution_hours": 24,
            },
            {
                "type_code": "GENL-04",
                "type_name": "Other Maintenance Issue",
                "default_priority": "Medium",
                "expected_resolution_hours": 24,
            },
        ],
    },
]


# ============================================================
# RESOLUTION TYPE DATA
# ============================================================

RESOLUTION_TYPE_DATA = [
    {
        "resolution_code": "FIXED",
        "resolution_name": "Fixed",
        "description": (
            "The issue was repaired and normal operation "
            "was restored."
        ),
    },
    {
        "resolution_code": "REPLACED",
        "resolution_name": "Replaced Component",
        "description": (
            "The faulty component or equipment was replaced."
        ),
    },
    {
        "resolution_code": "ADJUSTED",
        "resolution_name": "Adjusted",
        "description": (
            "The equipment or fixture was adjusted and tested."
        ),
    },
    {
        "resolution_code": "CLEANED",
        "resolution_name": "Cleaned",
        "description": (
            "The issue was resolved through cleaning."
        ),
    },
    {
        "resolution_code": "RESET",
        "resolution_name": "System Reset",
        "description": (
            "The system was reset and normal operation resumed."
        ),
    },
    {
        "resolution_code": "TEMP",
        "resolution_name": "Temporary Repair",
        "description": (
            "A temporary repair was completed while permanent "
            "corrective work remains pending."
        ),
    },
    {
        "resolution_code": "PERM",
        "resolution_name": "Permanent Repair",
        "description": (
            "Permanent corrective work was completed."
        ),
    },
    {
        "resolution_code": "ESCALATED",
        "resolution_name": "Vendor Escalation",
        "description": (
            "The incident was escalated to a specialist vendor."
        ),
    },
    {
        "resolution_code": "TENANT",
        "resolution_name": "Tenant Resolved",
        "description": (
            "The tenant confirmed that the issue was resolved "
            "without technician intervention."
        ),
    },
    {
        "resolution_code": "DUPLICATE",
        "resolution_name": "Duplicate Ticket",
        "description": (
            "The incident was closed because another ticket "
            "already covered the same issue."
        ),
    },
    {
        "resolution_code": "NOFAULT",
        "resolution_name": "No Issue Found",
        "description": (
            "Inspection found no active fault."
        ),
    },
    {
        "resolution_code": "CANCELLED",
        "resolution_name": "Cancelled",
        "description": (
            "The request was cancelled before completion."
        ),
    },
]


# ============================================================
# CATEGORY SEEDER
# ============================================================

def seed_incident_categories(
    db: Session,
) -> list[IncidentCategory]:

    logger.info(
        "Starting incident category seed process..."
    )

    existing_categories = list(
        db.scalars(
            select(IncidentCategory)
            .order_by(
                IncidentCategory.category_code
            )
        ).all()
    )

    existing_by_code = {
        category.category_code: category
        for category in existing_categories
    }

    existing_names = {
        category.category_name
        for category in existing_categories
    }

    created_count = 0

    for category_data in CATEGORY_DATA:

        category_code = category_data[
            "category_code"
        ]

        if category_code in existing_by_code:
            logger.info(
                "Skipping existing category: %s",
                category_code,
            )
            continue

        if (
            category_data["category_name"]
            in existing_names
        ):
            raise RuntimeError(
                "Category name already exists with "
                "a different category code: "
                f"{category_data['category_name']}"
            )

        category = IncidentCategory(
            category_code=category_code,
            category_name=category_data[
                "category_name"
            ],
            description=category_data[
                "description"
            ],
            default_priority=category_data[
                "default_priority"
            ],
            is_active=True,
        )

        db.add(category)
        db.flush()

        existing_by_code[category_code] = category
        existing_names.add(
            category.category_name
        )

        created_count += 1

    logger.info(
        "Created %s new incident categories.",
        created_count,
    )

    categories = list(
        db.scalars(
            select(IncidentCategory)
            .order_by(
                IncidentCategory.category_code
            )
        ).all()
    )

    logger.info(
        "Incident categories currently available: %s",
        len(categories),
    )

    return categories


# ============================================================
# INCIDENT TYPE SEEDER
# ============================================================

def seed_incident_types(
    db: Session,
    categories: list[IncidentCategory],
) -> list[IncidentType]:

    logger.info(
        "Starting incident type seed process..."
    )

    categories_by_code = {
        category.category_code: category
        for category in categories
    }

    existing_types = list(
        db.scalars(
            select(IncidentType)
            .order_by(
                IncidentType.type_code
            )
        ).all()
    )

    existing_by_code = {
        incident_type.type_code: incident_type
        for incident_type in existing_types
    }

    existing_category_names = {
        (
            incident_type.category_id,
            incident_type.type_name,
        )
        for incident_type in existing_types
    }

    created_count = 0

    for category_data in CATEGORY_DATA:

        category_code = category_data[
            "category_code"
        ]

        category = categories_by_code.get(
            category_code
        )

        if category is None:
            raise RuntimeError(
                "Incident type seeding failed because "
                f"category {category_code!r} does not exist."
            )

        for type_data in category_data["types"]:

            type_code = type_data[
                "type_code"
            ]

            if type_code in existing_by_code:
                logger.info(
                    "Skipping existing incident type: %s",
                    type_code,
                )
                continue

            category_name_key = (
                category.id,
                type_data["type_name"],
            )

            if (
                category_name_key
                in existing_category_names
            ):
                raise RuntimeError(
                    "Incident type name already exists "
                    "inside category "
                    f"{category.category_name}: "
                    f"{type_data['type_name']}"
                )

            incident_type = IncidentType(
                type_code=type_code,
                category_id=category.id,
                type_name=type_data[
                    "type_name"
                ],
                description=(
                    f"{type_data['type_name']} request "
                    f"under {category.category_name}."
                ),
                default_priority=type_data[
                    "default_priority"
                ],
                expected_resolution_hours=(
                    type_data[
                        "expected_resolution_hours"
                    ]
                ),
                is_active=True,
            )

            db.add(incident_type)
            db.flush()

            existing_by_code[type_code] = (
                incident_type
            )

            existing_category_names.add(
                category_name_key
            )

            created_count += 1

    logger.info(
        "Created %s new incident types.",
        created_count,
    )

    incident_types = list(
        db.scalars(
            select(IncidentType)
            .order_by(
                IncidentType.type_code
            )
        ).all()
    )

    logger.info(
        "Incident types currently available: %s",
        len(incident_types),
    )

    return incident_types


# ============================================================
# RESOLUTION TYPE SEEDER
# ============================================================

def seed_resolution_types(
    db: Session,
) -> list[ResolutionType]:

    logger.info(
        "Starting resolution type seed process..."
    )

    existing_resolutions = list(
        db.scalars(
            select(ResolutionType)
            .order_by(
                ResolutionType.resolution_code
            )
        ).all()
    )

    existing_by_code = {
        resolution.resolution_code: resolution
        for resolution in existing_resolutions
    }

    existing_names = {
        resolution.resolution_name
        for resolution in existing_resolutions
    }

    created_count = 0

    for resolution_data in RESOLUTION_TYPE_DATA:

        resolution_code = resolution_data[
            "resolution_code"
        ]

        if resolution_code in existing_by_code:
            logger.info(
                "Skipping existing resolution type: %s",
                resolution_code,
            )
            continue

        if (
            resolution_data["resolution_name"]
            in existing_names
        ):
            raise RuntimeError(
                "Resolution name already exists with "
                "a different code: "
                f"{resolution_data['resolution_name']}"
            )

        resolution_type = ResolutionType(
            resolution_code=resolution_code,
            resolution_name=resolution_data[
                "resolution_name"
            ],
            description=resolution_data[
                "description"
            ],
            status="Active",
            is_active=True,
        )

        db.add(resolution_type)
        db.flush()

        existing_by_code[
            resolution_code
        ] = resolution_type

        existing_names.add(
            resolution_type.resolution_name
        )

        created_count += 1

    logger.info(
        "Created %s new resolution types.",
        created_count,
    )

    resolutions = list(
        db.scalars(
            select(ResolutionType)
            .order_by(
                ResolutionType.resolution_code
            )
        ).all()
    )

    logger.info(
        "Resolution types currently available: %s",
        len(resolutions),
    )

    return resolutions


# ============================================================
# MASTER DATA VALIDATION
# ============================================================

def validate_master_data(
    db: Session,
) -> None:

    logger.info(
        "Starting master data validation..."
    )

    categories = list(
        db.scalars(
            select(IncidentCategory)
        ).all()
    )

    incident_types = list(
        db.scalars(
            select(IncidentType)
        ).all()
    )

    resolutions = list(
        db.scalars(
            select(ResolutionType)
        ).all()
    )

    if len(categories) != EXPECTED_CATEGORY_COUNT:
        raise RuntimeError(
            "Category validation failed. "
            f"Expected {EXPECTED_CATEGORY_COUNT}, "
            f"but found {len(categories)}."
        )

    if (
        len(incident_types)
        != EXPECTED_INCIDENT_TYPE_COUNT
    ):
        raise RuntimeError(
            "Incident type validation failed. "
            f"Expected {EXPECTED_INCIDENT_TYPE_COUNT}, "
            f"but found {len(incident_types)}."
        )

    if (
        len(resolutions)
        != EXPECTED_RESOLUTION_TYPE_COUNT
    ):
        raise RuntimeError(
            "Resolution type validation failed. "
            f"Expected {EXPECTED_RESOLUTION_TYPE_COUNT}, "
            f"but found {len(resolutions)}."
        )

    category_codes = [
        category.category_code
        for category in categories
    ]

    category_names = [
        category.category_name
        for category in categories
    ]

    type_codes = [
        incident_type.type_code
        for incident_type in incident_types
    ]

    resolution_codes = [
        resolution.resolution_code
        for resolution in resolutions
    ]

    resolution_names = [
        resolution.resolution_name
        for resolution in resolutions
    ]

    if (
        len(category_codes)
        != len(set(category_codes))
    ):
        raise RuntimeError(
            "Duplicate incident category codes found."
        )

    if (
        len(category_names)
        != len(set(category_names))
    ):
        raise RuntimeError(
            "Duplicate incident category names found."
        )

    if len(type_codes) != len(set(type_codes)):
        raise RuntimeError(
            "Duplicate incident type codes found."
        )

    if (
        len(resolution_codes)
        != len(set(resolution_codes))
    ):
        raise RuntimeError(
            "Duplicate resolution codes found."
        )

    if (
        len(resolution_names)
        != len(set(resolution_names))
    ):
        raise RuntimeError(
            "Duplicate resolution names found."
        )

    category_ids = {
        category.id
        for category in categories
    }

    orphan_types = [
        incident_type.type_code
        for incident_type in incident_types
        if incident_type.category_id
        not in category_ids
    ]

    if orphan_types:
        raise RuntimeError(
            "Incident types reference missing "
            f"categories: {orphan_types}"
        )

    inactive_categories = [
        category.category_code
        for category in categories
        if not category.is_active
    ]

    inactive_types = [
        incident_type.type_code
        for incident_type in incident_types
        if not incident_type.is_active
    ]

    inactive_resolutions = [
        resolution.resolution_code
        for resolution in resolutions
        if (
            not resolution.is_active
            or resolution.status != "Active"
        )
    ]

    if inactive_categories:
        raise RuntimeError(
            "Inactive seeded categories found: "
            f"{inactive_categories}"
        )

    if inactive_types:
        raise RuntimeError(
            "Inactive seeded incident types found: "
            f"{inactive_types}"
        )

    if inactive_resolutions:
        raise RuntimeError(
            "Inactive seeded resolution types found: "
            f"{inactive_resolutions}"
        )

    actual_type_counts = {
        category.category_code: 0
        for category in categories
    }

    categories_by_id = {
        category.id: category
        for category in categories
    }

    for incident_type in incident_types:
        category = categories_by_id[
            incident_type.category_id
        ]

        actual_type_counts[
            category.category_code
        ] += 1

    invalid_type_counts = {
        category_code: count
        for category_code, count
        in actual_type_counts.items()
        if count != 4
    }

    if invalid_type_counts:
        raise RuntimeError(
            "Every category must contain exactly "
            "four incident types. Invalid counts: "
            f"{invalid_type_counts}"
        )

    logger.info(
        "Master data validation completed successfully."
    )

    logger.info(
        "Categories: %s",
        len(categories),
    )

    logger.info(
        "Incident types: %s",
        len(incident_types),
    )

    logger.info(
        "Resolution types: %s",
        len(resolutions),
    )


# ============================================================
# SUMMARY
# ============================================================

def print_master_data_summary(
    db: Session,
) -> None:

    categories = list(
        db.scalars(
            select(IncidentCategory)
            .order_by(
                IncidentCategory.category_name
            )
        ).all()
    )

    incident_types = list(
        db.scalars(
            select(IncidentType)
        ).all()
    )

    resolutions = list(
        db.scalars(
            select(ResolutionType)
        ).all()
    )

    type_counts = {
        category.id: 0
        for category in categories
    }

    for incident_type in incident_types:
        type_counts[
            incident_type.category_id
        ] += 1

    logger.info("")
    logger.info("=" * 70)
    logger.info("MASTER DATA SEED SUMMARY")
    logger.info("=" * 70)

    logger.info(
        "Incident Categories : %s",
        len(categories),
    )

    logger.info(
        "Incident Types      : %s",
        len(incident_types),
    )

    logger.info(
        "Resolution Types    : %s",
        len(resolutions),
    )

    logger.info("")
    logger.info("Category Distribution")
    logger.info("---------------------")

    for category in categories:
        logger.info(
            "%-22s : %s types",
            category.category_name,
            type_counts[category.id],
        )

    logger.info("=" * 70)


# ============================================================
# COMPLETE MASTER DATA SEEDER
# ============================================================

def run_master_data_seed() -> None:

    logger.info("")
    logger.info("=" * 70)
    logger.info("TENANTCARE MASTER DATA SEEDER")
    logger.info("=" * 70)

    db: Session = SessionLocal()

    try:

        logger.info(
            "Starting database transaction..."
        )

        categories = seed_incident_categories(
            db
        )

        seed_incident_types(
            db=db,
            categories=categories,
        )

        seed_resolution_types(db)

        validate_master_data(db)

        db.commit()

        logger.info(
            "Database transaction committed."
        )

        print_master_data_summary(db)

    except Exception:

        db.rollback()

        logger.exception(
            "Master Data Seeder Failed"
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

    logger.info("")
    logger.info("=" * 70)
    logger.info(
        "TenantCare Enterprise Database Seeder"
    )
    logger.info(
        "Module : Master Data Seeder"
    )
    logger.info("=" * 70)

    run_master_data_seed()

    logger.info("")
    logger.info("=" * 70)
    logger.info(
        "Master Data Seeder Finished Successfully"
    )
    logger.info("=" * 70)


if __name__ == "__main__":
    main()