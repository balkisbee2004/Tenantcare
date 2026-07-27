from __future__ import annotations
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class IncidentType(Base):
    __tablename__ = "incident_types"

    __table_args__ = (
        UniqueConstraint(
            "category_id",
            "type_name",
            name="uq_incident_type_category_name",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    type_code: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        nullable=False,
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

    type_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        index=True,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    default_priority: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="Medium",
    )

    expected_resolution_hours: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    category = relationship(
        "IncidentCategory",
        back_populates="incident_types",
    )