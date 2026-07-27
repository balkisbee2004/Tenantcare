from datetime import datetime

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from app.schemas.technician import TechnicianResponse
from app.schemas.vendor import VendorResponse


class IncidentAssignmentResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    assignment_number: str
    incident_id: int
    assignment_sequence: int

    assignment_type: str
    assignment_status: str

    vendor: VendorResponse
    technician: TechnicianResponse

    assigned_by_role: str
    assigned_by_name: str
    assigned_at: datetime

    technician_response: str | None = None
    responded_at: datetime | None = None

    decline_reason: str | None = None

    travel_started_at: datetime | None = None
    arrived_at: datetime | None = None

    work_started_at: datetime | None = None
    work_paused_at: datetime | None = None
    work_resumed_at: datetime | None = None
    work_completed_at: datetime | None = None

    remarks: str | None = None

    created_at: datetime
    updated_at: datetime


class AssignmentAcceptRequest(BaseModel):
    technician_id: int = Field(
        gt=0,
    )

    remarks: str | None = Field(
        default=None,
        max_length=2000,
    )

    @field_validator("remarks")
    @classmethod
    def clean_remarks(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()

        return cleaned or None


class AssignmentDeclineRequest(BaseModel):
    technician_id: int = Field(
        gt=0,
    )

    decline_reason: str = Field(
        min_length=5,
        max_length=2000,
    )

    @field_validator("decline_reason")
    @classmethod
    def clean_decline_reason(
        cls,
        value: str,
    ) -> str:
        cleaned = value.strip()

        if len(cleaned) < 5:
            raise ValueError(
                "Decline reason must contain at least 5 characters."
            )

        return cleaned


class AssignmentTechnicianRequest(BaseModel):
    technician_id: int = Field(
        gt=0,
    )


class AssignmentPauseRequest(BaseModel):
    technician_id: int = Field(
        gt=0,
    )

    reason: str = Field(
        min_length=5,
        max_length=2000,
    )

    @field_validator("reason")
    @classmethod
    def clean_reason(
        cls,
        value: str,
    ) -> str:
        cleaned = value.strip()

        if len(cleaned) < 5:
            raise ValueError(
                "Pause reason must contain at least 5 characters."
            )

        return cleaned


class AssignmentCompleteRequest(BaseModel):
    technician_id: int = Field(
        gt=0,
    )

    remarks: str | None = Field(
        default=None,
        max_length=2000,
    )

    @field_validator("remarks")
    @classmethod
    def clean_completion_remarks(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()

        return cleaned or None


class AssignmentDeclineResponse(BaseModel):
    declined_assignment: IncidentAssignmentResponse

    reassigned: bool

    reassigned_assignment: (
        IncidentAssignmentResponse | None
    ) = None

    message: str