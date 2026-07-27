from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


PriorityValue = Literal[
    "Low",
    "Medium",
    "High",
    "Emergency",
]


class IncidentCategorySummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category_code: str
    category_name: str
    default_priority: str
    is_active: bool


class IncidentTypeBase(BaseModel):
    category_id: int = Field(gt=0)

    type_name: str = Field(
        min_length=2,
        max_length=150,
    )

    description: str | None = Field(
        default=None,
        max_length=1000,
    )

    default_priority: PriorityValue = "Medium"

    expected_resolution_hours: int | None = Field(
        default=None,
        ge=1,
        le=8760,
    )

    @field_validator("type_name")
    @classmethod
    def clean_type_name(cls, value: str) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError(
                "Incident type name cannot be empty."
            )

        return cleaned

    @field_validator("description")
    @classmethod
    def clean_description(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()

        return cleaned or None


class IncidentTypeCreate(IncidentTypeBase):
    pass


class IncidentTypeUpdate(BaseModel):
    category_id: int | None = Field(
        default=None,
        gt=0,
    )

    type_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )

    description: str | None = Field(
        default=None,
        max_length=1000,
    )

    default_priority: PriorityValue | None = None

    expected_resolution_hours: int | None = Field(
        default=None,
        ge=1,
        le=8760,
    )

    is_active: bool | None = None

    @field_validator("type_name")
    @classmethod
    def clean_type_name(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()

        if not cleaned:
            raise ValueError(
                "Incident type name cannot be empty."
            )

        return cleaned

    @field_validator("description")
    @classmethod
    def clean_description(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()

        return cleaned or None


class IncidentTypeResponse(IncidentTypeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    type_code: str
    is_active: bool

    category: IncidentCategorySummary

    created_at: datetime
    updated_at: datetime