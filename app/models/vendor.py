from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.incident_assignment import IncidentAssignment
    from app.models.service_mapping import ServiceMapping
    from app.models.technician import Technician


class Vendor(Base):
    __tablename__ = "vendors"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    vendor_code: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        nullable=False,
        index=True,
    )

    vendor_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        index=True,
    )

    contact_person: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    email: Mapped[str] = mapped_column(
        String(150),
        unique=True,
        nullable=False,
        index=True,
    )

    phone: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
        index=True,
    )

    emergency_contact: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    service_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    address: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    city: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    contract_start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    contract_end_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    contract_value: Mapped[Decimal | None] = mapped_column(
        Numeric(14, 2),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="Active",
        server_default="Active",
        index=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    technicians: Mapped[list["Technician"]] = relationship(
        "Technician",
        back_populates="vendor",
        passive_deletes=True,
    )

    service_mappings: Mapped[list["ServiceMapping"]] = relationship(
        "ServiceMapping",
        back_populates="vendor",
    )

    incident_assignments: Mapped[list["IncidentAssignment"]] = relationship(
        "IncidentAssignment",
        back_populates="vendor",
    )