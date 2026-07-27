from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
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
    from app.models.incident_assignment import IncidentAssignment
    from app.models.technician import Technician
    from app.models.technician_material_used import TechnicianMaterialUsed
    from app.models.technician_report_photo import TechnicianReportPhoto


class TechnicianWorkReport(Base):
    __tablename__ = "technician_work_reports"

    __table_args__ = (
        UniqueConstraint(
            "assignment_id",
            name="uq_technician_work_report_assignment",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    report_number: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
        index=True,
    )

    assignment_id: Mapped[int] = mapped_column(
        ForeignKey(
            "incident_assignments.id",
            ondelete="CASCADE",
        ),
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

    technician_id: Mapped[int] = mapped_column(
        ForeignKey(
            "technicians.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    findings: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    work_performed: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    recommendation: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    completion_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    resolution_result: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
    )

    follow_up_required: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )

    follow_up_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    preferred_follow_up_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
    )

    labour_minutes: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    report_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="Draft",
        server_default="Draft",
        index=True,
    )

    submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    returned_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    reviewed_by_role: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    reviewed_by_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    review_remarks: Mapped[str | None] = mapped_column(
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

    assignment: Mapped["IncidentAssignment"] = relationship(
        "IncidentAssignment",
    )

    incident: Mapped["Incident"] = relationship(
        "Incident",
    )

    technician: Mapped["Technician"] = relationship(
        "Technician",
    )

    materials: Mapped[list["TechnicianMaterialUsed"]] = relationship(
        "TechnicianMaterialUsed",
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="TechnicianMaterialUsed.id",
    )

    photos: Mapped[list["TechnicianReportPhoto"]] = relationship(
        "TechnicianReportPhoto",
        back_populates="report",
        cascade="all, delete-orphan",
        order_by="TechnicianReportPhoto.uploaded_at",
    )