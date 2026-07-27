from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


PriorityValue = Literal[
    "Low",
    "Medium",
    "High",
    "Emergency",
]


class IncidentCategoryBase(BaseModel):
    category_name: str = Field(
        min_length=2,
        max_length=100,
    )

    description: str | None = Field(
        default=None,
        max_length=1000,
    )

    default_priority: PriorityValue = "Medium"

    @field_validator("category_name")
    @classmethod
    def clean_category_name(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Category name cannot be empty.")

        return value

    @field_validator("description")
    @classmethod
    def clean_description(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        value = value.strip()
        return value or None


class IncidentCategoryCreate(IncidentCategoryBase):
    pass


class IncidentCategoryUpdate(BaseModel):
    category_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )

    description: str | None = Field(
        default=None,
        max_length=1000,
    )

    default_priority: PriorityValue | None = None
    is_active: bool | None = None

    @field_validator("category_name")
    @classmethod
    def clean_category_name(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        value = value.strip()

        if not value:
            raise ValueError("Category name cannot be empty.")

        return value

    @field_validator("description")
    @classmethod
    def clean_description(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        value = value.strip()
        return value or None


class IncidentCategoryResponse(IncidentCategoryBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    category_code: str
    is_active: bool
    created_at: datetime
    updated_at: datetime