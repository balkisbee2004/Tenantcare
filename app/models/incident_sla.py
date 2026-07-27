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
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

from app.database.base import Base


if TYPE_CHECKING:
    from app.models.incident import Incident
    from app.models.sla_policy import SLAPolicy


class IncidentSLA(Base):
    __tablename__ = "incident_slas"

    __table_args__ = (
        UniqueConstraint(
            "incident_id",
            name="uq_incident_sla_incident",
        ),
    )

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
        unique=True,
        index=True,
    )

    policy_id: Mapped[int] = mapped_column(
        ForeignKey(
            "sla_policies.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    priority: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
    )

    response_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    resolution_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    warning_percentage: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=80,
        server_default="80",
    )

    sla_started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    response_target_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    resolution_target_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )

    response_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    resolution_completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    response_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="Running",
        server_default="Running",
        index=True,
    )

    resolution_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="Running",
        server_default="Running",
        index=True,
    )

    overall_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="Running",
        server_default="Running",
        index=True,
    )

    response_breached: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        index=True,
    )

    resolution_breached: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        index=True,
    )

    response_duration_minutes: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    resolution_duration_minutes: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    response_delay_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    resolution_delay_minutes: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    response_remaining_minutes: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    resolution_remaining_minutes: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    response_warning: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )

    resolution_warning: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
    )

    last_calculated_at: Mapped[datetime | None] = mapped_column(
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
    )

    incident: Mapped["Incident"] = relationship(
        "Incident",
        back_populates="sla",
    )

    policy: Mapped["SLAPolicy"] = relationship(
        "SLAPolicy",
    )