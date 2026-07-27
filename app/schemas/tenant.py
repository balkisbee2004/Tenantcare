from datetime import date, datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


TenantStatus = Literal[
    "Active",
    "Notice Given",
    "Moved Out",
    "Inactive",
]


class TenantBase(BaseModel):
    tenant_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    phone: str = Field(min_length=8, max_length=30)
    ejari_number: str = Field(min_length=3, max_length=100)
    unit_id: int = Field(gt=0)
    move_in_date: date
    move_out_date: date | None = None
    tenant_status: TenantStatus = "Active"
    is_active: bool = True

    @field_validator(
        "tenant_name",
        "phone",
        "ejari_number",
    )
    @classmethod
    def clean_text(cls, value: str) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError("Field cannot be empty.")

        return cleaned

    @model_validator(mode="after")
    def validate_dates(self):
        if (
            self.move_out_date is not None
            and self.move_out_date < self.move_in_date
        ):
            raise ValueError(
                "Move-out date cannot be before move-in date."
            )

        return self


class TenantCreate(TenantBase):
    pass


class TenantUpdate(BaseModel):
    tenant_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )

    email: EmailStr | None = None

    phone: str | None = Field(
        default=None,
        min_length=8,
        max_length=30,
    )

    ejari_number: str | None = Field(
        default=None,
        min_length=3,
        max_length=100,
    )

    unit_id: int | None = Field(default=None, gt=0)
    move_in_date: date | None = None
    move_out_date: date | None = None
    tenant_status: TenantStatus | None = None
    is_active: bool | None = None

    @field_validator(
        "tenant_name",
        "phone",
        "ejari_number",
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


class BuildingSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    building_code: str
    building_name: str


class UnitSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    unit_code: str
    building_id: int
    floor: str
    unit_number: str
    unit_type: str
    occupancy_status: str
    building: BuildingSummary


class TenantResponse(TenantBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tenant_code: str
    created_at: datetime
    updated_at: datetime


class TenantDetailResponse(TenantResponse):
    unit: UnitSummary