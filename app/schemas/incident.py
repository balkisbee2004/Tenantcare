from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


IncidentScope = Literal[
    "Unit",
    "Neighbourhood Concern",
    "Common Area",
    "General Building",
]

IncidentPriority = Literal[
    "Low",
    "Medium",
    "High",
    "Emergency",
]

IncidentStatus = Literal[
    "New",
    "Awaiting Assignment",
    "Assigned",
    "Accepted",
    "Declined",
    "Travel",
    "Arrived",
    "Work Started",
    "Work Completed",
    "Report Submitted",
    "Report Returned",
    "Resolved",
    "Closed",
    "Reopened",
    "Cancelled",
]


class IncidentCreate(BaseModel):
    tenant_id: int = Field(gt=0)
    category_id: int = Field(gt=0)
    incident_type_id: int = Field(gt=0)
    incident_scope: IncidentScope
    priority: IncidentPriority | None = None

    issue_description: str = Field(
        min_length=5,
        max_length=3000,
    )

    issued_by_name: str = Field(
        min_length=2,
        max_length=150,
    )

    @field_validator(
        "issue_description",
        "issued_by_name",
    )
    @classmethod
    def clean_required_text(
        cls,
        value: str,
    ) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError(
                "Field cannot be empty."
            )

        return cleaned


class IncidentUpdate(BaseModel):
    category_id: int | None = Field(
        default=None,
        gt=0,
    )

    incident_type_id: int | None = Field(
        default=None,
        gt=0,
    )

    incident_scope: IncidentScope | None = None
    priority: IncidentPriority | None = None
    status: IncidentStatus | None = None

    issue_description: str | None = Field(
        default=None,
        min_length=5,
        max_length=3000,
    )

    changed_by_name: str = Field(
        min_length=2,
        max_length=150,
    )

    changed_by_role: str = Field(
        default="Admin",
        min_length=2,
        max_length=50,
    )

    remarks: str | None = Field(
        default=None,
        max_length=1000,
    )

    @field_validator(
        "issue_description",
        "changed_by_name",
        "changed_by_role",
        "remarks",
    )
    @classmethod
    def clean_optional_text(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()

        if not cleaned:
            return None

        return cleaned


class TenantTicketSummary(BaseModel):
    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    tenant_code: str
    tenant_name: str
    phone: str


class BuildingTicketSummary(BaseModel):
    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    building_code: str
    building_name: str


class UnitTicketSummary(BaseModel):
    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    unit_code: str
    unit_number: str


class IncidentCategoryTicketSummary(BaseModel):
    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    category_code: str
    category_name: str
    default_priority: str
    is_active: bool


class IncidentTypeTicketSummary(BaseModel):
    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    type_code: str
    type_name: str
    default_priority: str
    expected_resolution_hours: int | None
    is_active: bool


class IncidentHistoryResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    incident_id: int
    event_type: str
    old_status: str | None
    new_status: str | None
    field_name: str | None
    old_value: str | None
    new_value: str | None
    changed_by_role: str
    changed_by_name: str
    remarks: str | None
    created_at: datetime

class TechnicianSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    technician_code: str
    technician_name: str
    phone: str


class VendorSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vendor_code: str
    vendor_name: str


class IncidentAssignmentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    assignment_number: str
    assignment_status: str
    assignment_sequence: int

    technician: TechnicianSummary
    vendor: VendorSummary

class IncidentResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    ticket_number: str
    tenant_id: int
    building_id: int
    unit_id: int | None
    category_id: int
    incident_type_id: int

    tenant: TenantTicketSummary
    building: BuildingTicketSummary
    unit: UnitTicketSummary | None
    category: IncidentCategoryTicketSummary
    incident_type: IncidentTypeTicketSummary

    incident_scope: str
    priority: str
    issue_description: str
    status: str

    issued_scope: str
    issued_category: str
    issued_type: str
    issued_priority: str
    issued_by_role: str
    issued_by_name: str
    issued_at: datetime

    last_updated_by_role: str | None
    last_updated_by_name: str | None

    accepted_at: datetime | None
    declined_at: datetime | None
    assigned_at: datetime | None
    reassigned_at: datetime | None
    work_started_at: datetime | None
    work_paused_at: datetime | None
    work_resumed_at: datetime | None
    work_completed_at: datetime | None
    verified_at: datetime | None
    resolved_at: datetime | None
    closed_at: datetime | None
    reopened_at: datetime | None
    cancelled_at: datetime | None

    created_at: datetime
    updated_at: datetime

    assignments: list[IncidentAssignmentSummary] = Field(
        default_factory=list
    )
    
    history: list[IncidentHistoryResponse] = Field(
        default_factory=list
    )


class IncidentPageResponse(BaseModel):
    items: list[IncidentResponse]
    total: int
    skip: int
    limit: int


class IncidentDeleteResponse(BaseModel):
    message: str
    incident_id: int
    ticket_number: str
