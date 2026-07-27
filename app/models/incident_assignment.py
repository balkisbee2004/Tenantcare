from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

from app.database.base import Base

if TYPE_CHECKING:
    from app.models.incident import Incident
    from app.models.technician import Technician
    from app.models.vendor import Vendor


class IncidentAssignment(Base):
    __tablename__ = "incident_assignments"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    assignment_number: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
        index=True,
    )

    incident_id: Mapped[int] = mapped_column(
        ForeignKey(
            "incidents.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    assignment_sequence: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
    )

    vendor_id: Mapped[int] = mapped_column(
        ForeignKey(
            "vendors.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    technician_id: Mapped[int] = mapped_column(
        ForeignKey(
            "technicians.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    assignment_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="Automatic",
        server_default="Automatic",
    )

    assignment_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="Pending",
        server_default="Pending",
        index=True,
    )

    assigned_by_role: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    assigned_by_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    technician_response: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    responded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    decline_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    travel_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    arrived_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    work_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    work_paused_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    work_resumed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    work_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    remarks: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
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

    incident: Mapped["Incident"] = relationship(
        "Incident",
        back_populates="assignments",
    )

    vendor: Mapped["Vendor"] = relationship(
        "Vendor",
        back_populates="incident_assignments",
    )

    technician: Mapped["Technician"] = relationship(
        "Technician",
        back_populates="incident_assignments",
    )