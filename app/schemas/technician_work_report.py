from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.schemas.incident import IncidentResponse
from app.schemas.incident_assignment import IncidentAssignmentResponse
from app.schemas.technician import TechnicianResponse


ResolutionResult = Literal[
    "Resolved Completely",
    "Temporary Fix Applied",
    "Follow-up Required",
    "Unable to Resolve",
]

ReportStatus = Literal[
    "Draft",
    "Submitted",
    "Approved",
    "Returned",
]

PhotoType = Literal[
    "Before",
    "Completed Work",
    "Extra",
]


class MaterialCreate(BaseModel):
    material_name: str = Field(
        min_length=2,
        max_length=200,
    )

    quantity: Decimal = Field(
        gt=0,
        decimal_places=2,
    )

    unit: str = Field(
        min_length=1,
        max_length=50,
    )

    remarks: str | None = Field(
        default=None,
        max_length=1000,
    )

    @field_validator(
        "material_name",
        "unit",
    )
    @classmethod
    def clean_required_text(
        cls,
        value: str,
    ) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError("Field cannot be empty.")

        return cleaned

    @field_validator("remarks")
    @classmethod
    def clean_optional_text(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()

        return cleaned or None


class MaterialResponse(MaterialCreate):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    report_id: int
    created_at: datetime
    updated_at: datetime


class ReportPhotoResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    report_id: int

    photo_type: str

    original_filename: str
    stored_filename: str
    file_path: str
    content_type: str | None

    caption: str | None
    uploaded_at: datetime


class WorkReportCreate(BaseModel):
    assignment_id: int = Field(gt=0)
    technician_id: int = Field(gt=0)

    findings: str = Field(
        min_length=5,
        max_length=5000,
    )

    work_performed: str = Field(
        min_length=5,
        max_length=5000,
    )

    recommendation: str | None = Field(
        default=None,
        max_length=3000,
    )

    completion_notes: str | None = Field(
        default=None,
        max_length=3000,
    )

    resolution_result: ResolutionResult

    follow_up_reason: str | None = Field(
        default=None,
        max_length=3000,
    )

    preferred_follow_up_date: date | None = None

    materials: list[MaterialCreate] = Field(
        default_factory=list,
        max_length=100,
    )

    @field_validator(
        "findings",
        "work_performed",
    )
    @classmethod
    def clean_required_text(
        cls,
        value: str,
    ) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError("Field cannot be empty.")

        return cleaned

    @field_validator(
        "recommendation",
        "completion_notes",
        "follow_up_reason",
    )
    @classmethod
    def clean_optional_text(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()

        return cleaned or None

    @model_validator(mode="after")
    def validate_follow_up(self):
        if self.resolution_result == "Follow-up Required":
            if not self.follow_up_reason:
                raise ValueError(
                    "Follow-up reason is required."
                )

            if self.preferred_follow_up_date is None:
                raise ValueError(
                    "Preferred follow-up date is required."
                )

        else:
            self.follow_up_reason = None
            self.preferred_follow_up_date = None

        return self


class WorkReportUpdate(BaseModel):
    technician_id: int = Field(gt=0)

    findings: str | None = Field(
        default=None,
        min_length=5,
        max_length=5000,
    )

    work_performed: str | None = Field(
        default=None,
        min_length=5,
        max_length=5000,
    )

    recommendation: str | None = Field(
        default=None,
        max_length=3000,
    )

    completion_notes: str | None = Field(
        default=None,
        max_length=3000,
    )

    resolution_result: ResolutionResult | None = None

    follow_up_reason: str | None = Field(
        default=None,
        max_length=3000,
    )

    preferred_follow_up_date: date | None = None


class ReportSubmitRequest(BaseModel):
    technician_id: int = Field(gt=0)


class ReportApproveRequest(BaseModel):
    reviewed_by_name: str = Field(
        min_length=2,
        max_length=150,
    )

    remarks: str | None = Field(
        default=None,
        max_length=3000,
    )


class ReportReturnRequest(BaseModel):
    reviewed_by_name: str = Field(
        min_length=2,
        max_length=150,
    )

    remarks: str = Field(
        min_length=5,
        max_length=3000,
    )


class TechnicianWorkReportResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    report_number: str

    assignment_id: int
    incident_id: int
    technician_id: int

    findings: str
    work_performed: str
    recommendation: str | None
    completion_notes: str | None

    resolution_result: str

    follow_up_required: bool
    follow_up_reason: str | None
    preferred_follow_up_date: date | None

    labour_minutes: int | None
    report_status: str

    submitted_at: datetime | None
    approved_at: datetime | None
    returned_at: datetime | None

    reviewed_by_role: str | None
    reviewed_by_name: str | None
    review_remarks: str | None

    created_at: datetime
    updated_at: datetime

    incident: IncidentResponse
    assignment: IncidentAssignmentResponse
    technician: TechnicianResponse

    materials: list[MaterialResponse] = Field(
        default_factory=list,
    )

    photos: list[ReportPhotoResponse] = Field(
        default_factory=list,
    )