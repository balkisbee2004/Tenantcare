from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


UnitType = Literal[
    "Studio",
    "1BHK",
    "2BHK",
    "3BHK",
    "4BHK",
    "Parking",
    "Office",
    "Shop",
    "Storage",
]

OccupancyStatus = Literal[
    "Vacant",
    "Occupied",
    "Reserved",
    "Under Maintenance",
    "Blocked",
]


class UnitBase(BaseModel):
    building_id: int = Field(gt=0)

    floor: str = Field(
        min_length=1,
        max_length=30,
    )

    unit_number: str = Field(
        min_length=1,
        max_length=30,
    )

    unit_type: UnitType

    occupancy_status: OccupancyStatus = "Vacant"

    is_active: bool = True

    @field_validator("floor", "unit_number")
    @classmethod
    def clean_text(cls, value: str) -> str:
        cleaned_value = value.strip()

        if not cleaned_value:
            raise ValueError("This field cannot be empty.")

        return cleaned_value


class UnitCreate(UnitBase):
    pass


class UnitUpdate(BaseModel):
    building_id: int | None = Field(
        default=None,
        gt=0,
    )

    floor: str | None = Field(
        default=None,
        min_length=1,
        max_length=30,
    )

    unit_number: str | None = Field(
        default=None,
        min_length=1,
        max_length=30,
    )

    unit_type: UnitType | None = None

    occupancy_status: OccupancyStatus | None = None

    is_active: bool | None = None

    @field_validator("floor", "unit_number")
    @classmethod
    def clean_optional_text(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned_value = value.strip()

        if not cleaned_value:
            raise ValueError("This field cannot be empty.")

        return cleaned_value


class BuildingSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    building_code: str
    building_name: str


class UnitResponse(UnitBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    unit_code: str
    created_at: datetime
    updated_at: datetime


class UnitDetailResponse(UnitResponse):
    building: BuildingSummary