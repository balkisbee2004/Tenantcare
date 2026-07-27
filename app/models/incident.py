from __future__ import annotations
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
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
    from app.models.building import Building
    from app.models.incident_assignment import IncidentAssignment
    from app.models.incident_category import IncidentCategory
    from app.models.incident_type import IncidentType
    from app.models.tenant import Tenant
    from app.models.unit import Unit
    from app.models.incident_attachment import IncidentAttachment
    from app.models.incident_sla import IncidentSLA
    from app.models.notification import Notification


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    ticket_number: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
        index=True,
    )

    tenant_id: Mapped[int] = mapped_column(
        ForeignKey(
            "tenants.id",
            ondelete="RESTRICT",
        ),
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

    unit_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "units.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    category_id: Mapped[int] = mapped_column(
        ForeignKey(
            "incident_categories.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    incident_type_id: Mapped[int] = mapped_column(
        ForeignKey(
            "incident_types.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    incident_scope: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )

    priority: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="Medium",
        server_default="Medium",
        index=True,
    )

    issue_description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="New",
        server_default="New",
        index=True,
    )

    issued_scope: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    issued_category: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    issued_type: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    issued_priority: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    issued_by_role: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="Tenant",
        server_default="Tenant",
    )

    issued_by_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )

    last_updated_by_role: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    last_updated_by_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    declined_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    assigned_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    reassigned_at: Mapped[datetime | None] = mapped_column(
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

    verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    reopened_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    cancelled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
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
        index=True,
    )

    tenant: Mapped["Tenant"] = relationship(
        "Tenant",
    )

    building: Mapped["Building"] = relationship(
        "Building",
    )

    unit: Mapped["Unit | None"] = relationship(
        "Unit",
    )

    category: Mapped["IncidentCategory"] = relationship(
        "IncidentCategory",
    )

    incident_type: Mapped["IncidentType"] = relationship(
        "IncidentType",
    )

    assignments: Mapped[list["IncidentAssignment"]] = relationship(
        "IncidentAssignment",
        back_populates="incident",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="IncidentAssignment.assignment_sequence",
    )

    history: Mapped[list["IncidentHistory"]] = relationship(
        "IncidentHistory",
        back_populates="incident",
        cascade="all, delete-orphan",
        order_by="IncidentHistory.created_at",
    )
    attachments: Mapped[list["IncidentAttachment"]] = relationship(
        "IncidentAttachment",
        back_populates="incident",
        cascade="all, delete-orphan",
        order_by="IncidentAttachment.uploaded_at",
    )

    sla: Mapped["IncidentSLA | None"] = relationship(
        "IncidentSLA",
        back_populates="incident",
        cascade="all, delete-orphan",
        uselist=False,
    )

    notifications: Mapped[list["Notification"]] = relationship(
        "Notification",
        back_populates="incident",
        cascade="all, delete-orphan",
        order_by="Notification.created_at.desc()",
    )

class IncidentHistory(Base):
    __tablename__ = "incident_history"

    id: Mapped[int] = mapped_column(
        primary_key=True,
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

    event_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
    )

    old_status: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    new_status: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    field_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    old_value: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    new_value: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    changed_by_role: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    changed_by_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
    )

    remarks: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
    )

    incident: Mapped["Incident"] = relationship(
        "Incident",
        back_populates="history",
    )