from __future__ import annotations

import logging
import random
import re
from datetime import date, timedelta
from decimal import Decimal

from faker import Faker
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.models.tenant import Tenant
from app.models.technician import Technician
from app.models.unit import Unit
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
# RANDOM AND FAKER CONFIGURATION
# ============================================================

SEED_VALUE = 2026

random.seed(SEED_VALUE)

fake = Faker("en_US")
fake.seed_instance(SEED_VALUE)


# ============================================================
# SEED TARGET COUNTS
# ============================================================

TOTAL_VENDORS = 8
TOTAL_TECHNICIANS = 40
TOTAL_TENANTS = 450


# ============================================================
# DUBAI CONFIGURATION
# ============================================================

CITY_NAME = "Dubai"

DUBAI_AREAS = [
    "Downtown Dubai",
    "Dubai Marina",
    "Business Bay",
    "Jumeirah Lake Towers",
    "Al Barsha",
    "Deira",
    "Bur Dubai",
    "Dubai Silicon Oasis",
    "Jumeirah Village Circle",
    "Jumeirah Village Triangle",
    "International City",
    "Dubai Sports City",
    "Dubai Hills Estate",
    "Arabian Ranches",
    "Palm Jumeirah",
    "Dubai Creek Harbour",
    "Dubai Production City",
    "Motor City",
    "Dubai South",
    "Al Furjan",
]


# ============================================================
# VENDOR MASTER DATA
# ============================================================

VENDOR_DATA = [
    {
        "vendor_code": "VND-001",
        "vendor_name": "Elite Facility Management LLC",
        "service_type": "Integrated Facility Management",
        "contact_person": "Omar Khalid",
    },
    {
        "vendor_code": "VND-002",
        "vendor_name": "Emirates Technical Services LLC",
        "service_type": "Electrical and HVAC Services",
        "contact_person": "Ahmed Rahman",
    },
    {
        "vendor_code": "VND-003",
        "vendor_name": "Prime Plumbing Solutions LLC",
        "service_type": "Plumbing and Drainage Services",
        "contact_person": "Mohammed Faisal",
    },
    {
        "vendor_code": "VND-004",
        "vendor_name": "Dubai Cleaning Experts LLC",
        "service_type": "Cleaning and Housekeeping Services",
        "contact_person": "Fatima Hassan",
    },
    {
        "vendor_code": "VND-005",
        "vendor_name": "SecureGuard Services LLC",
        "service_type": "Security and Access Control",
        "contact_person": "Rashid Kareem",
    },
    {
        "vendor_code": "VND-006",
        "vendor_name": "Urban Civil Works LLC",
        "service_type": "Civil and Carpentry Services",
        "contact_person": "Yousef Ibrahim",
    },
    {
        "vendor_code": "VND-007",
        "vendor_name": "CoolAir Maintenance LLC",
        "service_type": "HVAC and Refrigeration Services",
        "contact_person": "Imran Saleem",
    },
    {
        "vendor_code": "VND-008",
        "vendor_name": "Perfect Paint and Decor LLC",
        "service_type": "Painting and Interior Maintenance",
        "contact_person": "Ali Nawaz",
    },
]


# ============================================================
# TECHNICIAN CONFIGURATION
# ============================================================

TECHNICIAN_DEPARTMENTS = [
    "Plumbing",
    "Electrical",
    "HVAC",
    "Cleaning",
    "Carpentry",
    "Civil",
    "Painting",
    "Security",
]

TECHNICIAN_AVAILABILITY = [
    "Available",
    "Available",
    "Available",
    "Available",
    "Busy",
    "On Leave",
]

TECHNICIAN_ACTIVE_STATUSES = [
    "Active",
    "Active",
    "Active",
    "Active",
    "Active",
    "Inactive",
]


# ============================================================
# TENANT CONFIGURATION
# ============================================================

TENANT_STATUSES = [
    "Active",
    "Active",
    "Active",
    "Active",
    "Active",
]

UNIT_OCCUPIED_STATUS = "Occupied"
UNIT_VACANT_STATUS = "Vacant"


# ============================================================
# DATE CONFIGURATION
# ============================================================

TODAY = date.today()

VENDOR_CONTRACT_MIN_START = date(2022, 1, 1)
VENDOR_CONTRACT_MAX_START = date(2025, 12, 31)

TECHNICIAN_MIN_START_DATE = date(2020, 1, 1)
TECHNICIAN_MAX_START_DATE = date(2026, 1, 1)

TENANT_MIN_MOVE_IN_DATE = date(2021, 1, 1)
TENANT_MAX_MOVE_IN_DATE = date(2026, 6, 30)


# ============================================================
# GENERAL HELPER FUNCTIONS
# ============================================================

def normalize_text(value: str) -> str:
    """
    Remove unwanted spaces and return clean text.
    """

    return " ".join(value.strip().split())


def slugify(value: str) -> str:
    """
    Convert text into a safe lowercase value for email creation.
    """

    value = normalize_text(value).lower()
    value = re.sub(r"[^a-z0-9]+", ".", value)
    return value.strip(".")


def random_date_between(
    start_date: date,
    end_date: date,
) -> date:
    """
    Return a deterministic random date between two dates.
    """

    if start_date > end_date:
        raise ValueError("start_date cannot be greater than end_date")

    total_days = (end_date - start_date).days

    return start_date + timedelta(
        days=random.randint(0, total_days)
    )


def generate_uae_phone(sequence_number: int) -> str:
    """
    Generate a unique UAE mobile number.
    """

    prefixes = [
        "050",
        "052",
        "054",
        "055",
        "056",
        "058",
    ]

    prefix = prefixes[
        (sequence_number - 1) % len(prefixes)
    ]

    subscriber_number = 1_000_000 + sequence_number

    return f"+971{prefix[1:]}{subscriber_number:07d}"


def generate_vendor_email(
    vendor_name: str,
    sequence_number: int,
) -> str:
    """
    Generate a unique vendor email address.
    """

    company_slug = slugify(vendor_name)

    company_slug = company_slug.replace(
        ".llc",
        "",
    ).strip(".")

    return (
        f"contact.{sequence_number:03d}"
        f"@{company_slug.replace('.', '')}.ae"
    )


def generate_tenant_email(
    tenant_name: str,
    sequence_number: int,
) -> str:
    """
    Generate a unique tenant email address.
    """

    name_slug = slugify(tenant_name)

    return (
        f"{name_slug}.{sequence_number:04d}"
        "@tenantcaremail.com"
    )


def generate_ejari_number(
    sequence_number: int,
) -> str:
    """
    Generate a unique Ejari number.
    """

    return f"EJARI-{TODAY.year}-{sequence_number:06d}"


def generate_emirates_id(
    sequence_number: int,
) -> str:
    """
    Generate a synthetic Emirates ID-style identifier.

    This is test data only.
    """

    birth_year = 1980 + (
        sequence_number % 25
    )

    unique_part = 1_000_000 + sequence_number

    check_digit = sequence_number % 10

    return (
        f"784-{birth_year}-"
        f"{unique_part:07d}-{check_digit}"
    )


def generate_employee_number(
    sequence_number: int,
) -> str:
    """
    Generate a unique technician employee number.
    """

    return f"EMP-{sequence_number:05d}"


def generate_contract_value(
    sequence_number: int,
) -> Decimal:
    """
    Generate a realistic annual vendor contract value.
    """

    base_values = [
        Decimal("250000.00"),
        Decimal("320000.00"),
        Decimal("400000.00"),
        Decimal("475000.00"),
        Decimal("550000.00"),
        Decimal("625000.00"),
        Decimal("700000.00"),
        Decimal("850000.00"),
    ]

    return base_values[
        (sequence_number - 1) % len(base_values)
    ]


def generate_vendor_address(
    vendor_name: str,
    sequence_number: int,
) -> str:
    """
    Generate a deterministic Dubai vendor address.
    """

    area = DUBAI_AREAS[
        (sequence_number - 1) % len(DUBAI_AREAS)
    ]

    office_number = 100 + sequence_number
    building_number = 10 + sequence_number

    return (
        f"Office {office_number}, "
        f"Building {building_number}, "
        f"{area}, Dubai, UAE"
    )


# ============================================================
# DATABASE LOOKUP HELPERS
# ============================================================

def get_existing_vendor_codes(
    db: Session,
) -> set[str]:
    """
    Return all existing vendor codes.
    """

    vendor_codes = db.scalars(
        select(Vendor.vendor_code)
    ).all()

    return set(vendor_codes)


def get_existing_vendor_emails(
    db: Session,
) -> set[str]:
    """
    Return all existing vendor email addresses.
    """

    vendor_emails = db.scalars(
        select(Vendor.email)
    ).all()

    return set(vendor_emails)


def get_existing_vendor_phones(
    db: Session,
) -> set[str]:
    """
    Return all existing vendor phone numbers.
    """

    vendor_phones = db.scalars(
        select(Vendor.phone)
    ).all()

    return set(vendor_phones)


def get_existing_technician_codes(
    db: Session,
) -> set[str]:
    """
    Return all existing technician codes.
    """

    technician_codes = db.scalars(
        select(Technician.technician_code)
    ).all()

    return set(technician_codes)


def get_existing_technician_phones(
    db: Session,
) -> set[str]:
    """
    Return all existing technician phone numbers.
    """

    technician_phones = db.scalars(
        select(Technician.phone)
    ).all()

    return set(technician_phones)


def get_existing_tenant_codes(
    db: Session,
) -> set[str]:
    """
    Return all existing tenant codes.
    """

    tenant_codes = db.scalars(
        select(Tenant.tenant_code)
    ).all()

    return set(tenant_codes)


def get_existing_tenant_emails(
    db: Session,
) -> set[str]:
    """
    Return all existing tenant email addresses.
    """

    tenant_emails = db.scalars(
        select(Tenant.email)
    ).all()

    return set(tenant_emails)


def get_existing_tenant_phones(
    db: Session,
) -> set[str]:
    """
    Return all existing tenant phone numbers.
    """

    tenant_phones = db.scalars(
        select(Tenant.phone)
    ).all()

    return set(tenant_phones)


def get_existing_ejari_numbers(
    db: Session,
) -> set[str]:
    """
    Return all existing Ejari numbers.
    """

    ejari_numbers = db.scalars(
        select(Tenant.ejari_number)
    ).all()

    return set(ejari_numbers)


def get_existing_active_tenant_unit_ids(
    db: Session,
) -> set[int]:
    """
    Return unit IDs that already have active tenants.
    """

    unit_ids = db.scalars(
        select(Tenant.unit_id).where(
            Tenant.is_active.is_(True),
            Tenant.tenant_status == "Active",
        )
    ).all()

    return set(unit_ids)


def get_active_units(
    db: Session,
) -> list[Unit]:
    """
    Return active units ordered by unit code.
    """

    units = db.scalars(
        select(Unit)
        .where(Unit.is_active.is_(True))
        .order_by(Unit.unit_code)
    ).all()

    return list(units)


def get_active_vendors(
    db: Session,
) -> list[Vendor]:
    """
    Return active vendors ordered by vendor code.
    """

    vendors = db.scalars(
        select(Vendor)
        .where(Vendor.is_active.is_(True))
        .order_by(Vendor.vendor_code)
    ).all()

    return list(vendors)

# ============================================================
# VENDOR SEEDER
# ============================================================

def build_vendor_record(
    vendor_data: dict[str, str],
    sequence_number: int,
) -> Vendor:
    """
    Build one Vendor SQLAlchemy object.
    """

    contract_start_date = random_date_between(
        VENDOR_CONTRACT_MIN_START,
        VENDOR_CONTRACT_MAX_START,
    )

    contract_duration_years = random.choice(
        [2, 3, 4, 5]
    )

    contract_end_date = date(
        contract_start_date.year + contract_duration_years,
        contract_start_date.month,
        contract_start_date.day,
    )

    phone = generate_uae_phone(
        sequence_number
    )

    emergency_contact = generate_uae_phone(
        sequence_number + 100
    )

    vendor_email = generate_vendor_email(
        vendor_data["vendor_name"],
        sequence_number,
    )

    return Vendor(
        vendor_code=vendor_data["vendor_code"],
        vendor_name=vendor_data["vendor_name"],
        contact_person=vendor_data["contact_person"],
        email=vendor_email,
        phone=phone,
        emergency_contact=emergency_contact,
        service_type=vendor_data["service_type"],
        address=generate_vendor_address(
            vendor_data["vendor_name"],
            sequence_number,
        ),
        city=CITY_NAME,
        contract_start_date=contract_start_date,
        contract_end_date=contract_end_date,
        contract_value=generate_contract_value(
            sequence_number
        ),
        status="Active",
        is_active=True,
    )


def seed_vendors(
    db: Session,
) -> list[Vendor]:
    """
    Seed vendor records safely.

    The function is idempotent and skips vendor codes,
    emails, and phone numbers that already exist.
    """

    logger.info(
        "Starting vendor seed process..."
    )

    existing_vendor_codes = (
        get_existing_vendor_codes(db)
    )

    existing_vendor_emails = (
        get_existing_vendor_emails(db)
    )

    existing_vendor_phones = (
        get_existing_vendor_phones(db)
    )

    vendors_to_create: list[Vendor] = []

    for sequence_number, vendor_data in enumerate(
        VENDOR_DATA,
        start=1,
    ):
        vendor_code = vendor_data[
            "vendor_code"
        ]

        vendor_email = generate_vendor_email(
            vendor_data["vendor_name"],
            sequence_number,
        )

        vendor_phone = generate_uae_phone(
            sequence_number
        )

        if vendor_code in existing_vendor_codes:
            logger.info(
                "Skipping existing vendor code: %s",
                vendor_code,
            )
            continue

        if vendor_email in existing_vendor_emails:
            logger.warning(
                "Skipping vendor %s because email "
                "already exists: %s",
                vendor_code,
                vendor_email,
            )
            continue

        if vendor_phone in existing_vendor_phones:
            logger.warning(
                "Skipping vendor %s because phone "
                "already exists: %s",
                vendor_code,
                vendor_phone,
            )
            continue

        vendor = build_vendor_record(
            vendor_data=vendor_data,
            sequence_number=sequence_number,
        )

        vendors_to_create.append(vendor)

        existing_vendor_codes.add(
            vendor.vendor_code
        )

        existing_vendor_emails.add(
            vendor.email
        )

        existing_vendor_phones.add(
            vendor.phone
        )

    if vendors_to_create:
        db.add_all(vendors_to_create)
        db.flush()

        logger.info(
            "Created %s new vendors.",
            len(vendors_to_create),
        )
    else:
        logger.info(
            "No new vendors were required."
        )

    vendors = get_active_vendors(db)

    logger.info(
        "Vendors currently available: %s",
        len(vendors),
    )

    return vendors


def validate_vendor_seed(
    db: Session,
) -> None:
    """
    Validate the vendor seed result.
    """

    vendors = db.scalars(
        select(Vendor).order_by(
            Vendor.vendor_code
        )
    ).all()

    vendor_list = list(vendors)

    if len(vendor_list) < TOTAL_VENDORS:
        raise RuntimeError(
            "Vendor validation failed. "
            f"Expected at least {TOTAL_VENDORS} vendors, "
            f"but found {len(vendor_list)}."
        )

    vendor_codes = [
        vendor.vendor_code
        for vendor in vendor_list
    ]

    vendor_emails = [
        vendor.email
        for vendor in vendor_list
    ]

    vendor_phones = [
        vendor.phone
        for vendor in vendor_list
    ]

    if len(vendor_codes) != len(
        set(vendor_codes)
    ):
        raise RuntimeError(
            "Vendor validation failed because "
            "duplicate vendor codes were found."
        )

    if len(vendor_emails) != len(
        set(vendor_emails)
    ):
        raise RuntimeError(
            "Vendor validation failed because "
            "duplicate vendor emails were found."
        )

    if len(vendor_phones) != len(
        set(vendor_phones)
    ):
        raise RuntimeError(
            "Vendor validation failed because "
            "duplicate vendor phone numbers were found."
        )

    inactive_vendors = [
        vendor.vendor_code
        for vendor in vendor_list
        if not vendor.is_active
    ]

    if inactive_vendors:
        logger.warning(
            "Inactive vendors found during validation: %s",
            inactive_vendors,
        )

    logger.info(
        "Vendor validation completed successfully."
    )
# ============================================================
# TECHNICIAN SEED CONFIGURATION
# ============================================================

TOTAL_TECHNICIANS = 40

TECHNICIAN_NAMES = [
    "Ahmed Raza",
    "Mohammed Imran",
    "Yousef Kareem",
    "Ali Hassan",
    "Rashid Mahmood",
    "Faisal Khan",
    "Omar Khalid",
    "Sajid Rahman",
    "Naveed Iqbal",
    "Bilal Ahmed",
    "Hassan Ali",
    "Imran Saleem",
    "Farhan Mohammed",
    "Abdul Kareem",
    "Sameer Abbas",
    "Waseem Akhtar",
    "Junaid Ahmed",
    "Salman Tariq",
    "Khalid Hussain",
    "Adnan Raza",
    "Arif Mohammed",
    "Tariq Mahmood",
    "Zahid Iqbal",
    "Rehan Khan",
    "Asif Rahman",
    "Kamran Ali",
    "Shahid Abbas",
    "Noman Ahmed",
    "Irfan Saleem",
    "Amir Hassan",
    "Fahad Kareem",
    "Usman Khalid",
    "Adeel Raza",
    "Waqar Mohammed",
    "Tanveer Ahmed",
    "Naseer Khan",
    "Haris Mahmood",
    "Sohail Iqbal",
    "Akbar Hussain",
    "Mazhar Rahman",
]


# Each tuple represents:
# (vendor_code, department)
#
# Final department distribution:
# Plumbing   : 6
# Electrical : 6
# HVAC       : 6
# Cleaning   : 5
# Carpentry  : 5
# Civil      : 4
# Painting   : 4
# Security   : 4
#
# Total      : 40

TECHNICIAN_STAFFING_PLAN = [
    # Plumbing – VND-001 and VND-003
    ("VND-001", "Plumbing"),
    ("VND-001", "Plumbing"),
    ("VND-001", "Plumbing"),
    ("VND-003", "Plumbing"),
    ("VND-003", "Plumbing"),
    ("VND-003", "Plumbing"),

    # Electrical – VND-002
    ("VND-002", "Electrical"),
    ("VND-002", "Electrical"),
    ("VND-002", "Electrical"),
    ("VND-002", "Electrical"),
    ("VND-002", "Electrical"),
    ("VND-002", "Electrical"),

    # HVAC – VND-002 and VND-007
    ("VND-002", "HVAC"),
    ("VND-002", "HVAC"),
    ("VND-002", "HVAC"),
    ("VND-007", "HVAC"),
    ("VND-007", "HVAC"),
    ("VND-007", "HVAC"),

    # Cleaning – VND-004
    ("VND-004", "Cleaning"),
    ("VND-004", "Cleaning"),
    ("VND-004", "Cleaning"),
    ("VND-004", "Cleaning"),
    ("VND-004", "Cleaning"),

    # Carpentry – VND-006
    ("VND-006", "Carpentry"),
    ("VND-006", "Carpentry"),
    ("VND-006", "Carpentry"),
    ("VND-006", "Carpentry"),
    ("VND-006", "Carpentry"),

    # Civil – VND-006
    ("VND-006", "Civil"),
    ("VND-006", "Civil"),
    ("VND-006", "Civil"),
    ("VND-006", "Civil"),

    # Painting – VND-008
    ("VND-008", "Painting"),
    ("VND-008", "Painting"),
    ("VND-008", "Painting"),
    ("VND-008", "Painting"),

    # Security – VND-005
    ("VND-005", "Security"),
    ("VND-005", "Security"),
    ("VND-005", "Security"),
    ("VND-005", "Security"),
]


EXPECTED_TECHNICIAN_DEPARTMENT_COUNTS = {
    "Plumbing": 6,
    "Electrical": 6,
    "HVAC": 6,
    "Cleaning": 5,
    "Carpentry": 5,
    "Civil": 4,
    "Painting": 4,
    "Security": 4,
}


EXPECTED_TECHNICIAN_AVAILABILITY_COUNTS = {
    "Available": 32,
    "Busy": 6,
    "On Leave": 2,
}


VALID_TECHNICIAN_DEPARTMENTS = set(
    EXPECTED_TECHNICIAN_DEPARTMENT_COUNTS.keys()
)

VALID_TECHNICIAN_AVAILABILITY = set(
    EXPECTED_TECHNICIAN_AVAILABILITY_COUNTS.keys()
)


# ============================================================
# TECHNICIAN HELPERS
# ============================================================

def generate_technician_code(index: int) -> str:
    return f"TECH-{index:04d}"


def generate_technician_phone(index: int) -> str:
    prefixes = ["50", "52", "54", "55", "56", "58"]
    prefix = prefixes[(index - 1) % len(prefixes)]

    return f"+971{prefix}{1001000 + index:07d}"


def generate_technician_employee_number(index: int) -> str:
    return f"EMP-{index:05d}"


def generate_technician_emirates_id(index: int) -> str:
    birth_year = 1980 + (index % 20)
    serial_number = 1000000 + index
    check_digit = index % 10

    return (
        f"784-{birth_year}-"
        f"{serial_number:07d}-"
        f"{check_digit}"
    )


def generate_technician_start_date(index: int) -> date:
    """
    Generates a deterministic joining date.

    Dates remain stable every time the seeder is executed.
    """

    deterministic_random = random.Random(
        71000 + index
    )

    earliest_date = date(2020, 1, 1)
    latest_date = date(2026, 6, 30)

    date_range = (
        latest_date - earliest_date
    ).days

    random_days = deterministic_random.randint(
        0,
        date_range,
    )

    return earliest_date + timedelta(
        days=random_days
    )


def determine_technician_availability(
    index: int,
) -> str:
    """
    Produces an exact availability distribution:

    TECH-0001 to TECH-0032 -> Available
    TECH-0033 to TECH-0038 -> Busy
    TECH-0039 to TECH-0040 -> On Leave
    """

    if index <= 32:
        return "Available"

    if index <= 38:
        return "Busy"

    return "On Leave"


def get_vendor_by_code(
    vendors_by_code: dict[str, Vendor],
    vendor_code: str,
) -> Vendor:
    vendor = vendors_by_code.get(vendor_code)

    if vendor is None:
        raise RuntimeError(
            "Technician seeding failed because "
            f"vendor {vendor_code!r} does not exist."
        )

    if not vendor.is_active:
        raise RuntimeError(
            "Technician seeding failed because "
            f"vendor {vendor_code!r} is inactive."
        )

    return vendor


# ============================================================
# BUILD TECHNICIAN RECORD
# ============================================================

def build_technician_record(
    index: int,
    vendor: Vendor,
    department: str,
) -> Technician:
    """
    Build one deterministic technician record.
    """

    if index < 1 or index > TOTAL_TECHNICIANS:
        raise ValueError(
            f"Technician index must be between "
            f"1 and {TOTAL_TECHNICIANS}."
        )

    if department not in VALID_TECHNICIAN_DEPARTMENTS:
        raise ValueError(
            f"Unsupported technician department: "
            f"{department!r}"
        )

    availability = determine_technician_availability(
        index
    )

    technician_name = TECHNICIAN_NAMES[
        index - 1
    ]

    return Technician(
        technician_code=generate_technician_code(
            index
        ),
        technician_name=technician_name,
        department=department,
        vendor_id=vendor.id,
        phone=generate_technician_phone(
            index
        ),
        active_status="Active",
        availability=availability,
        start_date=generate_technician_start_date(
            index
        ),
        end_date=None,
        id_number=generate_technician_emirates_id(
            index
        ),
        employee_number=(
            generate_technician_employee_number(
                index
            )
        ),
        is_active=True,
    )


# ============================================================
# SEED TECHNICIANS
# ============================================================

def seed_technicians(
    db: Session,
    vendors: list[Vendor] | None = None,
) -> list[Technician]:
    """
    Seed exactly 40 deterministic technicians.

    The function is idempotent:
    - Existing technician codes are preserved.
    - Missing technician codes are inserted.
    - Duplicate technicians are not created.
    """

    logger.info(
        "Starting technician seed process..."
    )

    if len(TECHNICIAN_STAFFING_PLAN) != TOTAL_TECHNICIANS:
        raise RuntimeError(
            "Technician staffing plan is invalid. "
            f"Expected {TOTAL_TECHNICIANS} entries, "
            f"but found "
            f"{len(TECHNICIAN_STAFFING_PLAN)}."
        )

    if len(TECHNICIAN_NAMES) < TOTAL_TECHNICIANS:
        raise RuntimeError(
            "Technician name pool does not contain "
            f"at least {TOTAL_TECHNICIANS} names."
        )

    if vendors is None:
        vendors = list(
            db.scalars(
                select(Vendor)
                .where(Vendor.is_active.is_(True))
                .order_by(Vendor.vendor_code)
            ).all()
        )

    vendors_by_code = {
        vendor.vendor_code: vendor
        for vendor in vendors
    }

    required_vendor_codes = {
        vendor_code
        for vendor_code, _department
        in TECHNICIAN_STAFFING_PLAN
    }

    missing_vendor_codes = sorted(
        required_vendor_codes
        - set(vendors_by_code.keys())
    )

    if missing_vendor_codes:
        raise RuntimeError(
            "Technician seeding cannot continue. "
            "The following vendors are missing: "
            f"{missing_vendor_codes}"
        )

    existing_technicians = list(
        db.scalars(
            select(Technician)
            .order_by(
                Technician.technician_code
            )
        ).all()
    )

    existing_by_code = {
        technician.technician_code: technician
        for technician in existing_technicians
    }

    existing_employee_numbers = {
        technician.employee_number
        for technician in existing_technicians
        if technician.employee_number
    }

    existing_id_numbers = {
        technician.id_number
        for technician in existing_technicians
        if technician.id_number
    }

    existing_phones = {
        technician.phone
        for technician in existing_technicians
        if technician.phone
    }

    new_technicians: list[Technician] = []

    for index, staffing_entry in enumerate(
        TECHNICIAN_STAFFING_PLAN,
        start=1,
    ):
        vendor_code, department = staffing_entry

        technician_code = (
            generate_technician_code(index)
        )

        if technician_code in existing_by_code:
            continue

        vendor = get_vendor_by_code(
            vendors_by_code=vendors_by_code,
            vendor_code=vendor_code,
        )

        technician = build_technician_record(
            index=index,
            vendor=vendor,
            department=department,
        )

        if (
            technician.employee_number
            in existing_employee_numbers
        ):
            raise RuntimeError(
                "Duplicate employee number detected: "
                f"{technician.employee_number}"
            )

        if (
            technician.id_number
            in existing_id_numbers
        ):
            raise RuntimeError(
                "Duplicate Emirates ID detected: "
                f"{technician.id_number}"
            )

        if technician.phone in existing_phones:
            raise RuntimeError(
                "Duplicate technician phone detected: "
                f"{technician.phone}"
            )

        existing_employee_numbers.add(
            technician.employee_number
        )

        existing_id_numbers.add(
            technician.id_number
        )

        existing_phones.add(
            technician.phone
        )

        new_technicians.append(
            technician
        )

    if new_technicians:
        db.add_all(new_technicians)

        # Flush makes generated IDs available while keeping
        # everything inside the outer transaction.
        db.flush()

        logger.info(
            "Created %s new technicians.",
            len(new_technicians),
        )
    else:
        logger.info(
            "No new technicians were required."
        )

    all_technicians = list(
        db.scalars(
            select(Technician)
            .order_by(
                Technician.technician_code
            )
        ).all()
    )

    logger.info(
        "Technicians currently available: %s",
        len(all_technicians),
    )

    return all_technicians


# ============================================================
# VALIDATE TECHNICIANS
# ============================================================

def validate_technician_seed(
    db: Session,
) -> None:
    """
    Validate technician seed integrity before commit.
    """

    technicians = list(
        db.scalars(
            select(Technician)
            .order_by(
                Technician.technician_code
            )
        ).all()
    )

    if len(technicians) != TOTAL_TECHNICIANS:
        raise RuntimeError(
            "Technician validation failed. "
            f"Expected exactly {TOTAL_TECHNICIANS} "
            f"technicians, but found "
            f"{len(technicians)}."
        )

    # --------------------------------------------------------
    # Required field validation
    # --------------------------------------------------------

    invalid_required_records = [
        technician.technician_code
        for technician in technicians
        if not technician.technician_code
        or not technician.technician_name
        or not technician.department
        or not technician.vendor_id
        or not technician.phone
        or not technician.employee_number
        or not technician.id_number
        or not technician.active_status
        or not technician.availability
        or not technician.start_date
    ]

    if invalid_required_records:
        raise RuntimeError(
            "Technician validation failed because "
            "required fields are missing for: "
            f"{invalid_required_records}"
        )

    # --------------------------------------------------------
    # Duplicate validation
    # --------------------------------------------------------

    duplicate_fields = {
        "technician_code": [
            technician.technician_code
            for technician in technicians
        ],
        "phone": [
            technician.phone
            for technician in technicians
        ],
        "employee_number": [
            technician.employee_number
            for technician in technicians
        ],
        "id_number": [
            technician.id_number
            for technician in technicians
        ],
    }

    for field_name, values in duplicate_fields.items():
        if len(values) != len(set(values)):
            raise RuntimeError(
                "Technician validation failed because "
                f"duplicate {field_name} values exist."
            )

    # --------------------------------------------------------
    # Department validation
    # --------------------------------------------------------

    actual_department_counts = {
        department: 0
        for department
        in EXPECTED_TECHNICIAN_DEPARTMENT_COUNTS
    }

    unknown_departments: set[str] = set()

    for technician in technicians:
        if (
            technician.department
            not in VALID_TECHNICIAN_DEPARTMENTS
        ):
            unknown_departments.add(
                technician.department
            )
            continue

        actual_department_counts[
            technician.department
        ] += 1

    if unknown_departments:
        raise RuntimeError(
            "Technician validation failed because "
            "unsupported departments were found: "
            f"{sorted(unknown_departments)}"
        )

    if (
        actual_department_counts
        != EXPECTED_TECHNICIAN_DEPARTMENT_COUNTS
    ):
        raise RuntimeError(
            "Technician department distribution "
            "validation failed. "
            f"Expected "
            f"{EXPECTED_TECHNICIAN_DEPARTMENT_COUNTS}, "
            f"but found {actual_department_counts}."
        )

    # --------------------------------------------------------
    # Availability validation
    # --------------------------------------------------------

    actual_availability_counts = {
        availability: 0
        for availability
        in EXPECTED_TECHNICIAN_AVAILABILITY_COUNTS
    }

    unknown_availability_values: set[str] = set()

    for technician in technicians:
        if (
            technician.availability
            not in VALID_TECHNICIAN_AVAILABILITY
        ):
            unknown_availability_values.add(
                technician.availability
            )
            continue

        actual_availability_counts[
            technician.availability
        ] += 1

    if unknown_availability_values:
        raise RuntimeError(
            "Technician validation failed because "
            "unsupported availability values were "
            "found: "
            f"{sorted(unknown_availability_values)}"
        )

    if (
        actual_availability_counts
        != EXPECTED_TECHNICIAN_AVAILABILITY_COUNTS
    ):
        raise RuntimeError(
            "Technician availability distribution "
            "validation failed. "
            f"Expected "
            f"{EXPECTED_TECHNICIAN_AVAILABILITY_COUNTS}, "
            f"but found "
            f"{actual_availability_counts}."
        )

    # --------------------------------------------------------
    # Vendor relationship validation
    # --------------------------------------------------------

    vendors = list(
        db.scalars(
            select(Vendor)
            .order_by(Vendor.vendor_code)
        ).all()
    )

    vendors_by_id = {
        vendor.id: vendor
        for vendor in vendors
    }

    actual_vendor_department_pairs = {
        (
            vendors_by_id[
                technician.vendor_id
            ].vendor_code,
            technician.department,
        )
        for technician in technicians
        if technician.vendor_id in vendors_by_id
    }

    allowed_vendor_department_pairs = set(
        TECHNICIAN_STAFFING_PLAN
    )

    invalid_vendor_assignments = sorted(
        actual_vendor_department_pairs
        - allowed_vendor_department_pairs
    )

    if invalid_vendor_assignments:
        raise RuntimeError(
            "Technician validation failed because "
            "invalid vendor-department assignments "
            "were found: "
            f"{invalid_vendor_assignments}"
        )

    orphan_technicians = [
        technician.technician_code
        for technician in technicians
        if technician.vendor_id
        not in vendors_by_id
    ]

    if orphan_technicians:
        raise RuntimeError(
            "Technician validation failed because "
            "these technicians reference missing "
            f"vendors: {orphan_technicians}"
        )

    expected_vendor_codes = {
        vendor_code
        for vendor_code, _department
        in TECHNICIAN_STAFFING_PLAN
    }

    actual_vendor_codes = {
        vendors_by_id[
            technician.vendor_id
        ].vendor_code
        for technician in technicians
    }

    missing_vendor_coverage = sorted(
        expected_vendor_codes
        - actual_vendor_codes
    )

    if missing_vendor_coverage:
        raise RuntimeError(
            "Technician validation failed because "
            "these vendors have no technicians: "
            f"{missing_vendor_coverage}"
        )

    # --------------------------------------------------------
    # Active-state validation
    # --------------------------------------------------------

    inactive_technicians = [
        technician.technician_code
        for technician in technicians
        if not technician.is_active
        or technician.active_status != "Active"
    ]

    if inactive_technicians:
        raise RuntimeError(
            "Technician validation failed because "
            "seeded technicians must be active: "
            f"{inactive_technicians}"
        )

    invalid_end_dates = [
        technician.technician_code
        for technician in technicians
        if technician.end_date is not None
    ]

    if invalid_end_dates:
        raise RuntimeError(
            "Technician validation failed because "
            "active technicians contain end dates: "
            f"{invalid_end_dates}"
        )

    logger.info(
        "Technician validation completed successfully."
    )

    logger.info(
        "Technician department distribution: %s",
        actual_department_counts,
    )

    logger.info(
        "Technician availability distribution: %s",
        actual_availability_counts,
    )
# ============================================================
# TENANT NAME DATA
# ============================================================

TENANT_FIRST_NAMES = [
    "Aarav",
    "Aisha",
    "Ahmed",
    "Akash",
    "Ali",
    "Amal",
    "Amira",
    "Ananya",
    "Arjun",
    "Aryan",
    "Bilal",
    "Daniel",
    "Deepak",
    "Diya",
    "Fatima",
    "Farhan",
    "Hana",
    "Harish",
    "Hassan",
    "Ibrahim",
    "Imran",
    "Isha",
    "Joseph",
    "Kabir",
    "Kareem",
    "Karthik",
    "Kavya",
    "Khalid",
    "Layla",
    "Mariam",
    "Meera",
    "Mohammed",
    "Nadia",
    "Naveen",
    "Neha",
    "Nikhil",
    "Noor",
    "Omar",
    "Priya",
    "Rahul",
    "Rania",
    "Reem",
    "Rohan",
    "Riya",
    "Sameer",
    "Sana",
    "Sara",
    "Shahid",
    "Sofia",
    "Vikram",
    "Yasmin",
    "Yousef",
    "Zain",
    "Zara",
]

TENANT_LAST_NAMES = [
    "Abbas",
    "Abdullah",
    "Ahmed",
    "Ali",
    "Ansari",
    "Babu",
    "Fernandes",
    "George",
    "Gupta",
    "Hameed",
    "Hassan",
    "Hussain",
    "Ibrahim",
    "Iqbal",
    "Joseph",
    "Khan",
    "Kumar",
    "Malik",
    "Mathew",
    "Menon",
    "Mohammed",
    "Nair",
    "Patel",
    "Qureshi",
    "Rahman",
    "Rao",
    "Rashid",
    "Reddy",
    "Roy",
    "Saleem",
    "Shah",
    "Sharma",
    "Sheikh",
    "Siddiqui",
    "Singh",
    "Thomas",
    "Varghese",
    "Verma",
]


# ============================================================
# TENANT HELPER FUNCTIONS
# ============================================================

def generate_tenant_code(
    sequence_number: int,
) -> str:
    """
    Generate a unique tenant code.
    """

    return f"TEN-{sequence_number:04d}"


def generate_tenant_name(
    sequence_number: int,
) -> str:
    """
    Generate a deterministic tenant name.
    """

    first_name = TENANT_FIRST_NAMES[
        (sequence_number - 1)
        % len(TENANT_FIRST_NAMES)
    ]

    last_name_index = (
        ((sequence_number - 1) * 7)
        % len(TENANT_LAST_NAMES)
    )

    last_name = TENANT_LAST_NAMES[
        last_name_index
    ]

    return f"{first_name} {last_name}"


def generate_tenant_phone(
    sequence_number: int,
) -> str:
    """
    Generate a unique UAE tenant phone number.

    Tenant numbers use a separate range from vendor
    and technician numbers.
    """

    return generate_uae_phone(
        sequence_number + 10_000
    )


def get_available_tenant_units(
    db: Session,
) -> list[Unit]:
    """
    Return active units that do not already have
    an active tenant.

    Units are ordered by unit code to keep the
    seed result deterministic.
    """

    occupied_unit_ids = (
        get_existing_active_tenant_unit_ids(db)
    )

    units = get_active_units(db)

    return [
        unit
        for unit in units
        if unit.id not in occupied_unit_ids
    ]


def select_units_for_tenants(
    available_units: list[Unit],
    required_count: int,
) -> list[Unit]:
    """
    Select units for new tenants.

    The selection is distributed across the complete
    unit collection instead of occupying only the first
    buildings in unit-code order.
    """

    if required_count < 0:
        raise ValueError(
            "required_count cannot be negative."
        )

    if required_count == 0:
        return []

    if len(available_units) < required_count:
        raise RuntimeError(
            "Tenant seed failed because there are not "
            "enough available units. "
            f"Required: {required_count}, "
            f"available: {len(available_units)}."
        )

    shuffled_units = list(available_units)

    random.shuffle(shuffled_units)

    selected_units = shuffled_units[
        :required_count
    ]

    selected_units.sort(
        key=lambda unit: unit.unit_code
    )

    return selected_units


def calculate_tenant_move_in_date(
    sequence_number: int,
) -> date:
    """
    Generate a realistic tenant move-in date.
    """

    move_in_date = random_date_between(
        TENANT_MIN_MOVE_IN_DATE,
        TENANT_MAX_MOVE_IN_DATE,
    )

    if move_in_date > TODAY:
        move_in_date = TODAY

    return move_in_date


def build_tenant_record(
    unit: Unit,
    sequence_number: int,
) -> Tenant:
    """
    Build one Tenant SQLAlchemy object.
    """

    tenant_name = generate_tenant_name(
        sequence_number
    )

    return Tenant(
        tenant_code=generate_tenant_code(
            sequence_number
        ),
        tenant_name=tenant_name,
        email=generate_tenant_email(
            tenant_name=tenant_name,
            sequence_number=sequence_number,
        ),
        phone=generate_tenant_phone(
            sequence_number
        ),
        ejari_number=generate_ejari_number(
            sequence_number
        ),
        unit_id=unit.id,
        move_in_date=(
            calculate_tenant_move_in_date(
                sequence_number
            )
        ),
        move_out_date=None,
        tenant_status="Active",
        is_active=True,
    )


def get_all_tenants(
    db: Session,
) -> list[Tenant]:
    """
    Return all tenants ordered by tenant code.
    """

    tenants = db.scalars(
        select(Tenant).order_by(
            Tenant.tenant_code
        )
    ).all()

    return list(tenants)


def get_active_tenants(
    db: Session,
) -> list[Tenant]:
    """
    Return all active tenants.
    """

    tenants = db.scalars(
        select(Tenant)
        .where(
            Tenant.is_active.is_(True),
            Tenant.tenant_status == "Active",
        )
        .order_by(Tenant.tenant_code)
    ).all()

    return list(tenants)


# ============================================================
# TENANT SEEDER
# ============================================================

def seed_tenants(
    db: Session,
) -> list[Tenant]:
    """
    Seed up to 450 active tenant records.

    Each active tenant is assigned to one active unit.
    Existing tenant codes, emails, phone numbers,
    Ejari numbers and active unit assignments are respected.
    """

    logger.info(
        "Starting tenant seed process..."
    )

    existing_tenant_codes = (
        get_existing_tenant_codes(db)
    )

    existing_tenant_emails = (
        get_existing_tenant_emails(db)
    )

    existing_tenant_phones = (
        get_existing_tenant_phones(db)
    )

    existing_ejari_numbers = (
        get_existing_ejari_numbers(db)
    )

    existing_active_unit_ids = (
        get_existing_active_tenant_unit_ids(db)
    )

    active_tenants_before = (
        get_active_tenants(db)
    )

    active_tenant_count = len(
        active_tenants_before
    )

    tenants_required = max(
        TOTAL_TENANTS - active_tenant_count,
        0,
    )

    logger.info(
        "Active tenants before seeding: %s",
        active_tenant_count,
    )

    logger.info(
        "New tenants required: %s",
        tenants_required,
    )

    if tenants_required == 0:
        logger.info(
            "Tenant target already reached. "
            "No new tenants are required."
        )

        synchronize_unit_occupancy(db)

        return get_all_tenants(db)

    available_units = (
        get_available_tenant_units(db)
    )

    logger.info(
        "Units available for tenant assignment: %s",
        len(available_units),
    )

    selected_units = select_units_for_tenants(
        available_units=available_units,
        required_count=tenants_required,
    )

    tenants_to_create: list[Tenant] = []

    selected_unit_index = 0
    sequence_number = 1

    maximum_sequence_attempts = max(
        TOTAL_TENANTS * 10,
        5_000,
    )

    while (
        len(tenants_to_create)
        < tenants_required
    ):
        if (
            sequence_number
            > maximum_sequence_attempts
        ):
            raise RuntimeError(
                "Tenant seed stopped because a unique "
                "tenant sequence could not be found."
            )

        tenant_code = generate_tenant_code(
            sequence_number
        )

        tenant_name = generate_tenant_name(
            sequence_number
        )

        tenant_email = generate_tenant_email(
            tenant_name=tenant_name,
            sequence_number=sequence_number,
        )

        tenant_phone = generate_tenant_phone(
            sequence_number
        )

        ejari_number = generate_ejari_number(
            sequence_number
        )

        has_duplicate_value = (
            tenant_code in existing_tenant_codes
            or tenant_email
            in existing_tenant_emails
            or tenant_phone
            in existing_tenant_phones
            or ejari_number
            in existing_ejari_numbers
        )

        if has_duplicate_value:
            sequence_number += 1
            continue

        unit = selected_units[
            selected_unit_index
        ]

        if unit.id in existing_active_unit_ids:
            selected_unit_index += 1
            sequence_number += 1
            continue

        tenant = build_tenant_record(
            unit=unit,
            sequence_number=sequence_number,
        )

        tenants_to_create.append(
            tenant
        )

        unit.occupancy_status = (
            UNIT_OCCUPIED_STATUS
        )

        existing_tenant_codes.add(
            tenant.tenant_code
        )

        existing_tenant_emails.add(
            tenant.email
        )

        existing_tenant_phones.add(
            tenant.phone
        )

        existing_ejari_numbers.add(
            tenant.ejari_number
        )

        existing_active_unit_ids.add(
            unit.id
        )

        selected_unit_index += 1
        sequence_number += 1

    if tenants_to_create:
        db.add_all(
            tenants_to_create
        )

        db.flush()

        logger.info(
            "Created %s new tenants.",
            len(tenants_to_create),
        )
    else:
        logger.info(
            "No new tenants were created."
        )

    synchronize_unit_occupancy(db)

    tenant_list = get_all_tenants(db)

    logger.info(
        "Tenants currently available: %s",
        len(tenant_list),
    )

    logger.info(
        "Active tenants currently available: %s",
        len(get_active_tenants(db)),
    )

    return tenant_list


# ============================================================
# UNIT OCCUPANCY SYNCHRONIZATION
# ============================================================

def synchronize_unit_occupancy(
    db: Session,
) -> None:
    """
    Synchronize unit occupancy_status using active tenants.

    An active unit with an active tenant becomes Occupied.
    An active unit without an active tenant becomes Vacant.
    """

    logger.info(
        "Synchronizing unit occupancy statuses..."
    )

    active_tenant_unit_ids = (
        get_existing_active_tenant_unit_ids(db)
    )

    active_units = get_active_units(db)

    occupied_count = 0
    vacant_count = 0
    updated_count = 0

    for unit in active_units:
        expected_status = (
            UNIT_OCCUPIED_STATUS
            if unit.id
            in active_tenant_unit_ids
            else UNIT_VACANT_STATUS
        )

        if (
            unit.occupancy_status
            != expected_status
        ):
            unit.occupancy_status = (
                expected_status
            )

            updated_count += 1

        if (
            expected_status
            == UNIT_OCCUPIED_STATUS
        ):
            occupied_count += 1
        else:
            vacant_count += 1

    db.flush()

    logger.info(
        "Unit occupancy synchronization completed. "
        "Updated: %s | Occupied: %s | Vacant: %s",
        updated_count,
        occupied_count,
        vacant_count,
    )


# ============================================================
# TENANT VALIDATION
# ============================================================

def validate_tenant_seed(
    db: Session,
) -> None:
    """
    Validate tenant uniqueness, unit assignments
    and occupancy status.
    """

    tenant_list = get_all_tenants(db)
    active_tenant_list = get_active_tenants(db)

    if len(active_tenant_list) < TOTAL_TENANTS:
        raise RuntimeError(
            "Tenant validation failed. "
            f"Expected at least {TOTAL_TENANTS} "
            "active tenants, but found "
            f"{len(active_tenant_list)}."
        )

    tenant_codes = [
        tenant.tenant_code
        for tenant in tenant_list
    ]

    tenant_emails = [
        tenant.email
        for tenant in tenant_list
    ]

    tenant_phones = [
        tenant.phone
        for tenant in tenant_list
    ]

    ejari_numbers = [
        tenant.ejari_number
        for tenant in tenant_list
    ]

    if len(tenant_codes) != len(
        set(tenant_codes)
    ):
        raise RuntimeError(
            "Tenant validation failed because "
            "duplicate tenant codes were found."
        )

    if len(tenant_emails) != len(
        set(tenant_emails)
    ):
        raise RuntimeError(
            "Tenant validation failed because "
            "duplicate tenant emails were found."
        )

    if len(tenant_phones) != len(
        set(tenant_phones)
    ):
        raise RuntimeError(
            "Tenant validation failed because "
            "duplicate tenant phone numbers were found."
        )

    if len(ejari_numbers) != len(
        set(ejari_numbers)
    ):
        raise RuntimeError(
            "Tenant validation failed because "
            "duplicate Ejari numbers were found."
        )

    active_tenant_unit_ids = [
        tenant.unit_id
        for tenant in active_tenant_list
    ]

    if len(active_tenant_unit_ids) != len(
        set(active_tenant_unit_ids)
    ):
        raise RuntimeError(
            "Tenant validation failed because "
            "multiple active tenants are assigned "
            "to the same unit."
        )

    missing_unit_tenants = [
        tenant.tenant_code
        for tenant in tenant_list
        if tenant.unit_id is None
    ]

    if missing_unit_tenants:
        raise RuntimeError(
            "Tenant validation failed because "
            "some tenants do not have units: "
            f"{missing_unit_tenants}"
        )

    occupied_unit_ids = set(
        active_tenant_unit_ids
    )

    active_units = get_active_units(db)

    incorrect_occupied_units = [
        unit.unit_code
        for unit in active_units
        if (
            unit.id in occupied_unit_ids
            and unit.occupancy_status
            != UNIT_OCCUPIED_STATUS
        )
    ]

    incorrect_vacant_units = [
        unit.unit_code
        for unit in active_units
        if (
            unit.id not in occupied_unit_ids
            and unit.occupancy_status
            != UNIT_VACANT_STATUS
        )
    ]

    if incorrect_occupied_units:
        raise RuntimeError(
            "Tenant validation failed because "
            "these occupied units have an incorrect "
            "occupancy status: "
            f"{incorrect_occupied_units}"
        )

    if incorrect_vacant_units:
        raise RuntimeError(
            "Tenant validation failed because "
            "these vacant units have an incorrect "
            "occupancy status: "
            f"{incorrect_vacant_units}"
        )

    total_active_units = len(
        active_units
    )

    occupied_units = len(
        occupied_unit_ids
    )

    vacant_units = (
        total_active_units - occupied_units
    )

    occupancy_percentage = (
        (
            occupied_units
            / total_active_units
        )
        * 100
        if total_active_units
        else 0
    )

    logger.info(
        "Total tenants: %s",
        len(tenant_list),
    )

    logger.info(
        "Active tenants: %s",
        len(active_tenant_list),
    )

    logger.info(
        "Occupied units: %s",
        occupied_units,
    )

    logger.info(
        "Vacant units: %s",
        vacant_units,
    )

    logger.info(
        "Occupancy percentage: %.2f%%",
        occupancy_percentage,
    )

    logger.info(
        "Tenant validation completed successfully."
    )

    # ============================================================
# COMPLETE PEOPLE SEEDER
# ============================================================

def run_people_seed() -> None:
    """
    Complete People Seeder.

    Execution Order

    1. Vendors
    2. Technicians
    3. Tenants
    4. Synchronize Unit Occupancy
    5. Validation
    """

    logger.info("")
    logger.info("=" * 70)
    logger.info("TENANTCARE PEOPLE SEEDER")
    logger.info("=" * 70)

    db: Session = SessionLocal()

    try:

        logger.info("Starting database transaction...")

        # --------------------------------------------------
        # Vendors
        # --------------------------------------------------

        vendors = seed_vendors(db)

        logger.info(
            "Vendor seed completed."
        )

        # --------------------------------------------------
        # Technicians
        # --------------------------------------------------

        technicians = seed_technicians(
            db=db,
            vendors=vendors,
        )

        logger.info(
            "Technician seed completed."
        )

        # --------------------------------------------------
        # Tenants
        # --------------------------------------------------

        tenants = seed_tenants(db)

        logger.info(
            "Tenant seed completed."
        )

        # --------------------------------------------------
        # Occupancy Synchronization
        # --------------------------------------------------

        synchronize_unit_occupancy(db)

        logger.info(
            "Occupancy synchronization completed."
        )

        # --------------------------------------------------
        # Validation
        # --------------------------------------------------

        logger.info("")
        logger.info("Running validations...")

        validate_vendor_seed(db)
        validate_technician_seed(db)
        validate_tenant_seed(db)

        logger.info(
            "All validations completed successfully."
        )

        # --------------------------------------------------
        # Commit
        # --------------------------------------------------

        db.commit()

        logger.info("")
        logger.info(
            "Database transaction committed."
        )

        # --------------------------------------------------
        # Summary
        # --------------------------------------------------

        print_people_summary(db)

    except Exception as ex:

        db.rollback()

        logger.exception(
            "People Seeder Failed"
        )

        logger.exception(ex)

        raise

    finally:

        db.close()

        logger.info(
            "Database session closed."
        )


# ============================================================
# SUMMARY
# ============================================================

def print_people_summary(
    db: Session,
) -> None:

    vendors = db.query(Vendor).count()

    technicians = db.query(
        Technician
    ).count()

    tenants = db.query(
        Tenant
    ).count()

    occupied = db.query(Unit).filter(
        Unit.occupancy_status == "Occupied"
    ).count()

    vacant = db.query(Unit).filter(
        Unit.occupancy_status == "Vacant"
    ).count()

    available = db.query(
        Technician
    ).filter(
        Technician.availability == "Available"
    ).count()

    busy = db.query(
        Technician
    ).filter(
        Technician.availability == "Busy"
    ).count()

    leave = db.query(
        Technician
    ).filter(
        Technician.availability == "On Leave"
    ).count()

    logger.info("")
    logger.info("=" * 70)
    logger.info("PEOPLE SEED SUMMARY")
    logger.info("=" * 70)

    logger.info("Vendors          : %s", vendors)
    logger.info("Technicians      : %s", technicians)
    logger.info("Tenants          : %s", tenants)

    logger.info("Occupied Units   : %s", occupied)
    logger.info("Vacant Units     : %s", vacant)

    logger.info("")
    logger.info("Technician Availability")
    logger.info("------------------------")

    logger.info("Available : %s", available)
    logger.info("Busy      : %s", busy)
    logger.info("On Leave  : %s", leave)

    logger.info("=" * 70)

    # ============================================================
# MAIN
# ============================================================

def main() -> None:
    """
    Entry point for the People Seeder.
    """

    logger.info("")
    logger.info("=" * 70)
    logger.info("TenantCare Enterprise Database Seeder")
    logger.info("Module : People Seeder")
    logger.info("=" * 70)

    run_people_seed()

    logger.info("")
    logger.info("=" * 70)
    logger.info("People Seeder Finished Successfully")
    logger.info("=" * 70)


if __name__ == "__main__":
    main()
