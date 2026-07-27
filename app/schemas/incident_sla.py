from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class IncidentSLASummary(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    ticket_number: str
    priority: str
    status: str
    issued_at: datetime


class SLAPolicySummary(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    policy_code: str
    priority: str
    response_minutes: int
    resolution_minutes: int
    warning_percentage: int
    is_active: bool


class IncidentSLAResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    incident_id: int
    policy_id: int

    priority: str

    response_minutes: int
    resolution_minutes: int
    warning_percentage: int

    sla_started_at: datetime
    response_target_at: datetime
    resolution_target_at: datetime

    response_completed_at: datetime | None = None
    resolution_completed_at: datetime | None = None

    response_status: str
    resolution_status: str
    overall_status: str

    response_breached: bool
    resolution_breached: bool

    response_duration_minutes: int | None = None
    resolution_duration_minutes: int | None = None

    response_delay_minutes: int
    resolution_delay_minutes: int

    response_remaining_minutes: int | None = None
    resolution_remaining_minutes: int | None = None

    response_warning: bool
    resolution_warning: bool

    last_calculated_at: datetime | None = None

    created_at: datetime
    updated_at: datetime

    incident: IncidentSLASummary
    policy: SLAPolicySummary


class SLARefreshResponse(BaseModel):
    refreshed_count: int = Field(
        ge=0,
    )

    message: str