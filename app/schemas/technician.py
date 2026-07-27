from datetime import date, datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


TechnicianActiveStatus = Literal[
    "Active",
    "Inactive",
    "Contract Ended",
]

TechnicianAvailability = Literal[
    "Available",
    "Busy",
    "On Leave",
    "Off Duty",
    "Inactive",
]


class TechnicianBase(BaseModel):
    technician_name: str = Field(
        min_length=2,
        max_length=150,
    )

    department: str = Field(
        min_length=2,
        max_length=100,
    )

    vendor_id: int | None = Field(
        default=None,
        gt=0,
    )

    phone: str = Field(
        min_length=8,
        max_length=30,
    )

    active_status: TechnicianActiveStatus = "Active"

    availability: TechnicianAvailability = "Available"

    start_date: date
    end_date: date | None = None

    id_number: str = Field(
        min_length=3,
        max_length=100,
    )

    employee_number: str = Field(
        min_length=2,
        max_length=100,
    )

    is_active: bool = True

    @field_validator(
        "technician_name",
        "department",
        "phone",
        "id_number",
        "employee_number",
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

    @model_validator(mode="after")
    def validate_dates_and_status(self):
        if (
            self.end_date is not None
            and self.end_date < self.start_date
        ):
            raise ValueError(
                "End date cannot be before start date."
            )

        if not self.is_active:
            self.active_status = "Inactive"
            self.availability = "Inactive"

        return self


class TechnicianCreate(TechnicianBase):
    pass


class TechnicianUpdate(BaseModel):
    technician_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )

    department: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )

    vendor_id: int | None = Field(
        default=None,
        gt=0,
    )

    phone: str | None = Field(
        default=None,
        min_length=8,
        max_length=30,
    )

    active_status: TechnicianActiveStatus | None = None

    availability: TechnicianAvailability | None = None

    start_date: date | None = None
    end_date: date | None = None

    id_number: str | None = Field(
        default=None,
        min_length=3,
        max_length=100,
    )

    employee_number: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )

    is_active: bool | None = None

    @field_validator(
        "technician_name",
        "department",
        "phone",
        "id_number",
        "employee_number",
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
            raise ValueError("Field cannot be empty.")

        return cleaned


class VendorSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vendor_code: str
    vendor_name: str
    service_type: str
    status: str
    is_active: bool


class TechnicianResponse(TechnicianBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    technician_code: str
    created_at: datetime
    updated_at: datetime


class TechnicianDetailResponse(TechnicianResponse):
    vendor: VendorSummary | None = None