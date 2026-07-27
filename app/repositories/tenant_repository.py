from datetime import date

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.building import Building
from app.models.tenant import Tenant
from app.models.unit import Unit
from app.schemas.tenant import TenantCreate, TenantUpdate
from app.services.code_generator import generate_code


def get_tenant(
    db: Session,
    tenant_id: int,
) -> Tenant | None:
    query = (
        select(Tenant)
        .options(
            joinedload(Tenant.unit).joinedload(Unit.building)
        )
        .where(Tenant.id == tenant_id)
    )

    return db.execute(query).scalar_one_or_none()


def get_tenants(
    db: Session,
    search: str | None = None,
    building_id: int | None = None,
    unit_id: int | None = None,
    tenant_status: str | None = None,
    is_active: bool | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[Tenant]:
    query = (
        select(Tenant)
        .options(
            joinedload(Tenant.unit).joinedload(Unit.building)
        )
        .join(Unit, Tenant.unit_id == Unit.id)
        .join(Building, Unit.building_id == Building.id)
    )

    if search:
        search_value = f"%{search.strip()}%"

        query = query.where(
            or_(
                Tenant.tenant_code.ilike(search_value),
                Tenant.tenant_name.ilike(search_value),
                Tenant.email.ilike(search_value),
                Tenant.phone.ilike(search_value),
                Tenant.ejari_number.ilike(search_value),
                Unit.unit_code.ilike(search_value),
                Unit.unit_number.ilike(search_value),
                Building.building_code.ilike(search_value),
                Building.building_name.ilike(search_value),
            )
        )

    if building_id is not None:
        query = query.where(
            Unit.building_id == building_id
        )

    if unit_id is not None:
        query = query.where(
            Tenant.unit_id == unit_id
        )

    if tenant_status:
        query = query.where(
            func.lower(Tenant.tenant_status)
            == tenant_status.strip().lower()
        )

    if is_active is not None:
        query = query.where(
            Tenant.is_active == is_active
        )

    query = (
        query.order_by(Tenant.id.desc())
        .offset(skip)
        .limit(limit)
    )

    return list(
        db.execute(query).scalars().unique().all()
    )


def get_unit(
    db: Session,
    unit_id: int,
) -> Unit | None:
    return db.get(Unit, unit_id)


def validate_dates(
    move_in_date: date,
    move_out_date: date | None,
) -> None:
    if (
        move_out_date is not None
        and move_out_date < move_in_date
    ):
        raise ValueError(
            "Move-out date cannot be before move-in date."
        )


def validate_unique_fields(
    db: Session,
    email: str,
    phone: str,
    ejari_number: str,
    exclude_tenant_id: int | None = None,
) -> None:
    email_query = select(Tenant).where(
        func.lower(Tenant.email)
        == email.strip().lower()
    )

    phone_query = select(Tenant).where(
        Tenant.phone == phone.strip()
    )

    ejari_query = select(Tenant).where(
        func.lower(Tenant.ejari_number)
        == ejari_number.strip().lower()
    )

    if exclude_tenant_id is not None:
        email_query = email_query.where(
            Tenant.id != exclude_tenant_id
        )
        phone_query = phone_query.where(
            Tenant.id != exclude_tenant_id
        )
        ejari_query = ejari_query.where(
            Tenant.id != exclude_tenant_id
        )

    if db.execute(email_query).scalar_one_or_none():
        raise ValueError("Tenant email already exists.")

    if db.execute(phone_query).scalar_one_or_none():
        raise ValueError(
            "Tenant phone number already exists."
        )

    if db.execute(ejari_query).scalar_one_or_none():
        raise ValueError("Ejari number already exists.")


def tenant_has_moved_out(
    tenant_status: str,
    is_active: bool,
    move_out_date: date | None,
) -> bool:
    return (
        tenant_status in {"Moved Out", "Inactive"}
        or is_active is False
        or move_out_date is not None
    )


def create_tenant(
    db: Session,
    tenant_data: TenantCreate,
) -> Tenant:
    validate_dates(
        tenant_data.move_in_date,
        tenant_data.move_out_date,
    )

    validate_unique_fields(
        db=db,
        email=str(tenant_data.email),
        phone=tenant_data.phone,
        ejari_number=tenant_data.ejari_number,
    )

    unit = get_unit(db, tenant_data.unit_id)

    if unit is None:
        raise ValueError(
            "Selected unit does not exist."
        )

    if not unit.is_active:
        raise ValueError("Selected unit is inactive.")

    moved_out = tenant_has_moved_out(
        tenant_status=tenant_data.tenant_status,
        is_active=tenant_data.is_active,
        move_out_date=tenant_data.move_out_date,
    )

    if (
        not moved_out
        and unit.occupancy_status != "Vacant"
    ):
        raise ValueError(
            "Selected unit is not vacant."
        )

    tenant = Tenant(
        tenant_code=generate_code(
            db=db,
            model=Tenant,
            code_column=Tenant.tenant_code,
            prefix="TNT",
        ),
        tenant_name=tenant_data.tenant_name.strip(),
        email=str(tenant_data.email).strip().lower(),
        phone=tenant_data.phone.strip(),
        ejari_number=tenant_data.ejari_number.strip(),
        unit_id=tenant_data.unit_id,
        move_in_date=tenant_data.move_in_date,
        move_out_date=tenant_data.move_out_date,
        tenant_status=tenant_data.tenant_status,
        is_active=tenant_data.is_active,
    )

    unit.occupancy_status = (
        "Vacant" if moved_out else "Occupied"
    )

    try:
        db.add(tenant)
        db.commit()
        db.refresh(tenant)

    except Exception:
        db.rollback()
        raise

    return get_tenant(db, tenant.id)


def update_tenant(
    db: Session,
    tenant: Tenant,
    tenant_data: TenantUpdate,
) -> Tenant:
    values = tenant_data.model_dump(
        exclude_unset=True
    )

    new_email = str(
        values.get("email", tenant.email)
    )

    new_phone = values.get(
        "phone",
        tenant.phone,
    )

    new_ejari = values.get(
        "ejari_number",
        tenant.ejari_number,
    )

    validate_unique_fields(
        db=db,
        email=new_email,
        phone=new_phone,
        ejari_number=new_ejari,
        exclude_tenant_id=tenant.id,
    )

    new_move_in = values.get(
        "move_in_date",
        tenant.move_in_date,
    )

    new_move_out = values.get(
        "move_out_date",
        tenant.move_out_date,
    )

    validate_dates(
        new_move_in,
        new_move_out,
    )

    old_unit = get_unit(db, tenant.unit_id)

    new_unit_id = values.get(
        "unit_id",
        tenant.unit_id,
    )

    new_unit = get_unit(db, new_unit_id)

    if new_unit is None:
        raise ValueError(
            "Selected unit does not exist."
        )

    if not new_unit.is_active:
        raise ValueError("Selected unit is inactive.")

    new_status = values.get(
        "tenant_status",
        tenant.tenant_status,
    )

    new_is_active = values.get(
        "is_active",
        tenant.is_active,
    )

    moved_out = tenant_has_moved_out(
        tenant_status=new_status,
        is_active=new_is_active,
        move_out_date=new_move_out,
    )

    changing_unit = new_unit_id != tenant.unit_id

    if (
        changing_unit
        and not moved_out
        and new_unit.occupancy_status != "Vacant"
    ):
        raise ValueError(
            "Selected unit is not vacant."
        )

    if "tenant_name" in values:
        values["tenant_name"] = (
            values["tenant_name"].strip()
        )

    if "email" in values:
        values["email"] = (
            str(values["email"]).strip().lower()
        )

    if "phone" in values:
        values["phone"] = values["phone"].strip()

    if "ejari_number" in values:
        values["ejari_number"] = (
            values["ejari_number"].strip()
        )

    for field, value in values.items():
        setattr(tenant, field, value)

    if changing_unit and old_unit is not None:
        old_unit.occupancy_status = "Vacant"

    new_unit.occupancy_status = (
        "Vacant" if moved_out else "Occupied"
    )

    try:
        db.commit()
        db.refresh(tenant)

    except Exception:
        db.rollback()
        raise

    return get_tenant(db, tenant.id)


def deactivate_tenant(
    db: Session,
    tenant: Tenant,
) -> Tenant:
    tenant.is_active = False
    tenant.tenant_status = "Inactive"

    unit = get_unit(db, tenant.unit_id)

    if unit is not None:
        unit.occupancy_status = "Vacant"

    try:
        db.commit()
        db.refresh(tenant)

    except Exception:
        db.rollback()
        raise

    return get_tenant(db, tenant.id)