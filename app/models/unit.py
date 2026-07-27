from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.building import Building
    from app.models.tenant import Tenant


class Unit(Base):
    __tablename__ = "units"

    __table_args__ = (
        UniqueConstraint(
            "building_id",
            "floor",
            "unit_number",
            name="uq_units_building_floor_number",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    unit_code: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        nullable=False,
        index=True,
    )

    building_id: Mapped[int] = mapped_column(
        ForeignKey(
            "buildings.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    floor: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )

    unit_number: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )

    unit_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    occupancy_status: Mapped[str] = mapped_column(
        String(30),
        default="Vacant",
        nullable=False,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    building: Mapped["Building"] = relationship(
        "Building",
        back_populates="units",
    )

    tenants: Mapped[list["Tenant"]] = relationship(
        "Tenant",
        back_populates="unit",
    )
