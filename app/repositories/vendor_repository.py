from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.vendor import Vendor
from app.schemas.vendor import VendorCreate, VendorUpdate
from app.services.code_generator import generate_code


def get_vendor(
    db: Session,
    vendor_id: int,
) -> Vendor | None:
    return db.get(Vendor, vendor_id)


def get_vendors(
    db: Session,
    search: str | None = None,
    service_type: str | None = None,
    city: str | None = None,
    status: str | None = None,
    is_active: bool | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[Vendor]:
    query = select(Vendor)

    if search:
        search_value = f"%{search.strip()}%"

        query = query.where(
            or_(
                Vendor.vendor_code.ilike(search_value),
                Vendor.vendor_name.ilike(search_value),
                Vendor.contact_person.ilike(search_value),
                Vendor.email.ilike(search_value),
                Vendor.phone.ilike(search_value),
                Vendor.emergency_contact.ilike(search_value),
                Vendor.service_type.ilike(search_value),
                Vendor.city.ilike(search_value),
            )
        )

    if service_type:
        query = query.where(
            func.lower(Vendor.service_type)
            == service_type.strip().lower()
        )

    if city:
        query = query.where(
            func.lower(Vendor.city)
            == city.strip().lower()
        )

    if status:
        query = query.where(
            func.lower(Vendor.status)
            == status.strip().lower()
        )

    if is_active is not None:
        query = query.where(
            Vendor.is_active == is_active
        )

    query = (
        query.order_by(Vendor.id.desc())
        .offset(skip)
        .limit(limit)
    )

    return list(db.execute(query).scalars().all())


def validate_contract_dates(
    contract_start_date: date,
    contract_end_date: date,
) -> None:
    if contract_end_date < contract_start_date:
        raise ValueError(
            "Contract end date cannot be before contract start date."
        )


def validate_unique_fields(
    db: Session,
    email: str,
    phone: str,
    exclude_vendor_id: int | None = None,
) -> None:
    email_query = select(Vendor).where(
        func.lower(Vendor.email)
        == email.strip().lower()
    )

    phone_query = select(Vendor).where(
        Vendor.phone == phone.strip()
    )

    if exclude_vendor_id is not None:
        email_query = email_query.where(
            Vendor.id != exclude_vendor_id
        )

        phone_query = phone_query.where(
            Vendor.id != exclude_vendor_id
        )

    if db.execute(email_query).scalar_one_or_none():
        raise ValueError("Vendor email already exists.")

    if db.execute(phone_query).scalar_one_or_none():
        raise ValueError(
            "Vendor phone number already exists."
        )


def calculate_vendor_status(
    contract_end_date: date,
    requested_status: str,
    is_active: bool,
) -> str:
    if not is_active:
        return "Inactive"

    if requested_status == "Suspended":
        return "Suspended"

    if contract_end_date < date.today():
        return "Expired"

    return requested_status


def create_vendor(
    db: Session,
    vendor_data: VendorCreate,
) -> Vendor:
    validate_contract_dates(
        contract_start_date=vendor_data.contract_start_date,
        contract_end_date=vendor_data.contract_end_date,
    )

    validate_unique_fields(
        db=db,
        email=str(vendor_data.email),
        phone=vendor_data.phone,
    )

    final_status = calculate_vendor_status(
        contract_end_date=vendor_data.contract_end_date,
        requested_status=vendor_data.status,
        is_active=vendor_data.is_active,
    )

    vendor = Vendor(
        vendor_code=generate_code(
            db=db,
            model=Vendor,
            code_column=Vendor.vendor_code,
            prefix="VND",
        ),
        vendor_name=vendor_data.vendor_name.strip(),
        contact_person=vendor_data.contact_person.strip(),
        email=str(vendor_data.email).strip().lower(),
        phone=vendor_data.phone.strip(),
        emergency_contact=(
            vendor_data.emergency_contact.strip()
            if vendor_data.emergency_contact
            else None
        ),
        service_type=vendor_data.service_type,
        address=vendor_data.address.strip(),
        city=vendor_data.city.strip(),
        contract_start_date=vendor_data.contract_start_date,
        contract_end_date=vendor_data.contract_end_date,
        contract_value=vendor_data.contract_value,
        status=final_status,
        is_active=vendor_data.is_active,
    )

    try:
        db.add(vendor)
        db.commit()
        db.refresh(vendor)

    except Exception:
        db.rollback()
        raise

    return vendor


def update_vendor(
    db: Session,
    vendor: Vendor,
    vendor_data: VendorUpdate,
) -> Vendor:
    values = vendor_data.model_dump(
        exclude_unset=True
    )

    new_email = str(
        values.get("email", vendor.email)
    )

    new_phone = values.get(
        "phone",
        vendor.phone,
    )

    validate_unique_fields(
        db=db,
        email=new_email,
        phone=new_phone,
        exclude_vendor_id=vendor.id,
    )

    new_start_date = values.get(
        "contract_start_date",
        vendor.contract_start_date,
    )

    new_end_date = values.get(
        "contract_end_date",
        vendor.contract_end_date,
    )

    validate_contract_dates(
        contract_start_date=new_start_date,
        contract_end_date=new_end_date,
    )

    text_fields = {
        "vendor_name",
        "contact_person",
        "phone",
        "emergency_contact",
        "address",
        "city",
    }

    for field in text_fields:
        if field in values and values[field] is not None:
            values[field] = values[field].strip()

    if "email" in values:
        values["email"] = (
            str(values["email"]).strip().lower()
        )

    new_is_active = values.get(
        "is_active",
        vendor.is_active,
    )

    requested_status = values.get(
        "status",
        vendor.status,
    )

    values["status"] = calculate_vendor_status(
        contract_end_date=new_end_date,
        requested_status=requested_status,
        is_active=new_is_active,
    )

    for field, value in values.items():
        setattr(vendor, field, value)

    try:
        db.commit()
        db.refresh(vendor)

    except Exception:
        db.rollback()
        raise

    return vendor


def deactivate_vendor(
    db: Session,
    vendor: Vendor,
) -> Vendor:
    vendor.is_active = False
    vendor.status = "Inactive"

    try:
        db.commit()
        db.refresh(vendor)

    except Exception:
        db.rollback()
        raise

    return vendor