from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.technician import Technician
from app.models.vendor import Vendor
from app.schemas.technician import (
    TechnicianCreate,
    TechnicianUpdate,
)
from app.services.code_generator import generate_code


def get_technician(
    db: Session,
    technician_id: int,
) -> Technician | None:
    query = (
        select(Technician)
        .options(joinedload(Technician.vendor))
        .where(Technician.id == technician_id)
    )

    return db.execute(query).scalar_one_or_none()


def get_technicians(
    db: Session,
    search: str | None = None,
    vendor_id: int | None = None,
    department: str | None = None,
    active_status: str | None = None,
    availability: str | None = None,
    is_active: bool | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[Technician]:
    query = (
        select(Technician)
        .options(joinedload(Technician.vendor))
    )

    if search:
        search_value = f"%{search.strip()}%"

        query = query.outerjoin(
            Vendor,
            Technician.vendor_id == Vendor.id,
        ).where(
            or_(
                Technician.technician_code.ilike(
                    search_value
                ),
                Technician.technician_name.ilike(
                    search_value
                ),
                Technician.department.ilike(
                    search_value
                ),
                Technician.phone.ilike(search_value),
                Technician.id_number.ilike(
                    search_value
                ),
                Technician.employee_number.ilike(
                    search_value
                ),
                Vendor.vendor_code.ilike(search_value),
                Vendor.vendor_name.ilike(search_value),
            )
        )

    if vendor_id is not None:
        query = query.where(
            Technician.vendor_id == vendor_id
        )

    if department:
        query = query.where(
            func.lower(Technician.department)
            == department.strip().lower()
        )

    if active_status:
        query = query.where(
            func.lower(Technician.active_status)
            == active_status.strip().lower()
        )

    if availability:
        query = query.where(
            func.lower(Technician.availability)
            == availability.strip().lower()
        )

    if is_active is not None:
        query = query.where(
            Technician.is_active == is_active
        )

    query = (
        query.order_by(Technician.id.desc())
        .offset(skip)
        .limit(limit)
    )

    return list(
        db.execute(query).scalars().unique().all()
    )


def get_vendor(
    db: Session,
    vendor_id: int | None,
) -> Vendor | None:
    if vendor_id is None:
        return None

    return db.get(Vendor, vendor_id)


def validate_vendor(
    db: Session,
    vendor_id: int | None,
) -> Vendor | None:
    if vendor_id is None:
        return None

    vendor = get_vendor(db, vendor_id)

    if vendor is None:
        raise ValueError(
            "Selected vendor does not exist."
        )

    if not vendor.is_active:
        raise ValueError(
            "Selected vendor is inactive."
        )

    if vendor.status != "Active":
        raise ValueError(
            f"Selected vendor status is {vendor.status}."
        )

    return vendor


def validate_dates(
    start_date: date,
    end_date: date | None,
) -> None:
    if (
        end_date is not None
        and end_date < start_date
    ):
        raise ValueError(
            "End date cannot be before start date."
        )


def validate_unique_fields(
    db: Session,
    phone: str,
    id_number: str,
    employee_number: str,
    exclude_technician_id: int | None = None,
) -> None:
    phone_query = select(Technician).where(
        Technician.phone == phone.strip()
    )

    id_number_query = select(Technician).where(
        func.lower(Technician.id_number)
        == id_number.strip().lower()
    )

    employee_number_query = select(Technician).where(
        func.lower(Technician.employee_number)
        == employee_number.strip().lower()
    )

    if exclude_technician_id is not None:
        phone_query = phone_query.where(
            Technician.id != exclude_technician_id
        )

        id_number_query = id_number_query.where(
            Technician.id != exclude_technician_id
        )

        employee_number_query = (
            employee_number_query.where(
                Technician.id != exclude_technician_id
            )
        )

    if db.execute(phone_query).scalar_one_or_none():
        raise ValueError(
            "Technician phone number already exists."
        )

    if db.execute(
        id_number_query
    ).scalar_one_or_none():
        raise ValueError(
            "Technician ID number already exists."
        )

    if db.execute(
        employee_number_query
    ).scalar_one_or_none():
        raise ValueError(
            "Technician employee number already exists."
        )


def calculate_technician_values(
    active_status: str,
    availability: str,
    is_active: bool,
    end_date: date | None,
) -> tuple[str, str, bool]:
    normalized_status = (
        active_status.strip().title()
        if active_status
        else "Active"
    )

    normalized_availability = (
        availability.strip().title()
        if availability
        else "Available"
    )

    if not is_active:
        return "Inactive", "Inactive", False

    if (
        end_date is not None
        and end_date < date.today()
    ):
        return "Contract Ended", "Inactive", False

    if normalized_status in {
        "Inactive",
        "Contract Ended",
    }:
        return normalized_status, "Inactive", False

    if normalized_status != "Active":
        raise ValueError(
            "Active status must be Active, Inactive, or Contract Ended."
        )

    allowed_availability = {
        "Available",
        "Busy",
        "On Leave",
        "Unavailable",
    }

    if normalized_availability not in allowed_availability:
        raise ValueError(
            "Availability must be Available, Busy, On Leave, or Unavailable."
        )

    return (
        "Active",
        normalized_availability,
        True,
    )


def create_technician(
    db: Session,
    technician_data: TechnicianCreate,
) -> Technician:
    validate_vendor(
        db=db,
        vendor_id=technician_data.vendor_id,
    )

    validate_dates(
        start_date=technician_data.start_date,
        end_date=technician_data.end_date,
    )

    validate_unique_fields(
        db=db,
        phone=technician_data.phone,
        id_number=technician_data.id_number,
        employee_number=(
            technician_data.employee_number
        ),
    )

    (
        final_status,
        final_availability,
        final_is_active,
    ) = calculate_technician_values(
        active_status=technician_data.active_status,
        availability=technician_data.availability,
        is_active=technician_data.is_active,
        end_date=technician_data.end_date,
    )

    technician = Technician(
        technician_code=generate_code(
            db=db,
            model=Technician,
            code_column=Technician.technician_code,
            prefix="TEC",
        ),
        technician_name=(
            technician_data.technician_name.strip()
        ),
        department=(
            technician_data.department.strip()
        ),
        vendor_id=technician_data.vendor_id,
        phone=technician_data.phone.strip(),
        active_status=final_status,
        availability=final_availability,
        start_date=technician_data.start_date,
        end_date=technician_data.end_date,
        id_number=technician_data.id_number.strip(),
        employee_number=(
            technician_data.employee_number.strip()
        ),
        is_active=final_is_active,
    )

    try:
        db.add(technician)
        db.commit()
        db.refresh(technician)

    except Exception:
        db.rollback()
        raise

    return get_technician(db, technician.id)


def update_technician(
    db: Session,
    technician: Technician,
    technician_data: TechnicianUpdate,
) -> Technician:
    values = technician_data.model_dump(
        exclude_unset=True
    )

    new_vendor_id = values.get(
        "vendor_id",
        technician.vendor_id,
    )

    validate_vendor(
        db=db,
        vendor_id=new_vendor_id,
    )

    new_start_date = values.get(
        "start_date",
        technician.start_date,
    )

    new_end_date = values.get(
        "end_date",
        technician.end_date,
    )

    validate_dates(
        start_date=new_start_date,
        end_date=new_end_date,
    )

    new_phone = values.get(
        "phone",
        technician.phone,
    )

    new_id_number = values.get(
        "id_number",
        technician.id_number,
    )

    new_employee_number = values.get(
        "employee_number",
        technician.employee_number,
    )

    validate_unique_fields(
        db=db,
        phone=new_phone,
        id_number=new_id_number,
        employee_number=new_employee_number,
        exclude_technician_id=technician.id,
    )

    text_fields = {
        "technician_name",
        "department",
        "phone",
        "id_number",
        "employee_number",
    }

    for field in text_fields:
        if field in values:
            values[field] = values[field].strip()

    new_status = values.get(
        "active_status",
        technician.active_status,
    )

    new_availability = values.get(
        "availability",
        technician.availability,
    )

    new_is_active = values.get(
        "is_active",
        technician.is_active,
    )

    (
        final_status,
        final_availability,
        final_is_active,
    ) = calculate_technician_values(
        active_status=new_status,
        availability=new_availability,
        is_active=new_is_active,
        end_date=new_end_date,
    )

    values["active_status"] = final_status
    values["availability"] = final_availability
    values["is_active"] = final_is_active

    for field, value in values.items():
        setattr(technician, field, value)

    try:
        db.commit()
        db.refresh(technician)

    except Exception:
        db.rollback()
        raise

    return get_technician(db, technician.id)


def deactivate_technician(
    db: Session,
    technician: Technician,
) -> Technician:
    technician.active_status = "Inactive"
    technician.availability = "Inactive"
    technician.is_active = False

    try:
        db.commit()
        db.refresh(technician)

    except Exception:
        db.rollback()
        raise

    return get_technician(db, technician.id)