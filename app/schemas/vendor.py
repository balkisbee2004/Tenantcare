from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


VendorStatus = Literal[
    "Active",
    "Expired",
    "Suspended",
    "Inactive",
]


ServiceType = str

class VendorBase(BaseModel):
    vendor_name: str = Field(
        min_length=2,
        max_length=150,
    )

    contact_person: str = Field(
        min_length=2,
        max_length=150,
    )

    email: EmailStr

    phone: str = Field(
        min_length=8,
        max_length=30,
    )

    emergency_contact: str | None = Field(
        default=None,
        min_length=8,
        max_length=30,
    )

    service_type: str

    address: str = Field(
        min_length=5,
        max_length=500,
    )

    city: str = Field(
        min_length=2,
        max_length=100,
    )

    contract_start_date: date
    contract_end_date: date

    contract_value: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=14,
        decimal_places=2,
    )

    status: VendorStatus = "Active"
    is_active: bool = True

    @field_validator(
        "vendor_name",
        "contact_person",
        "phone",
        "emergency_contact",
        "address",
        "city",
    )
    @classmethod
    def clean_text(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()

        if not cleaned:
            raise ValueError("Field cannot be empty.")

        return cleaned

    @model_validator(mode="after")
    def validate_contract_dates(self):
        if self.contract_end_date < self.contract_start_date:
            raise ValueError(
                "Contract end date cannot be before contract start date."
            )

        return self


class VendorCreate(VendorBase):
    pass


class VendorUpdate(BaseModel):
    vendor_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )

    contact_person: str | None = Field(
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

    emergency_contact: str | None = Field(
        default=None,
        min_length=8,
        max_length=30,
    )

    service_type: ServiceType | None = None

    address: str | None = Field(
        default=None,
        min_length=5,
        max_length=500,
    )

    city: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )

    contract_start_date: date | None = None
    contract_end_date: date | None = None

    contract_value: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=14,
        decimal_places=2,
    )

    status: VendorStatus | None = None
    is_active: bool | None = None

    @field_validator(
        "vendor_name",
        "contact_person",
        "phone",
        "emergency_contact",
        "address",
        "city",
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


class VendorResponse(VendorBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    vendor_code: str
    created_at: datetime
    updated_at: datetime