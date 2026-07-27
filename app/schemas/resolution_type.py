from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


ResolutionStatus = Literal["Active", "Inactive"]


class ResolutionTypeBase(BaseModel):
    resolution_name: str = Field(
        min_length=2,
        max_length=100,
    )

    description: str | None = Field(
        default=None,
        max_length=500,
    )

    status: ResolutionStatus = "Active"
    is_active: bool = True

    @field_validator("resolution_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError(
                "Resolution name cannot be empty."
            )

        return cleaned


class ResolutionTypeCreate(ResolutionTypeBase):
    pass


class ResolutionTypeUpdate(BaseModel):
    resolution_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )

    description: str | None = Field(
        default=None,
        max_length=500,
    )

    status: ResolutionStatus | None = None
    is_active: bool | None = None


class ResolutionTypeResponse(ResolutionTypeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    resolution_code: str
    created_at: datetime
    updated_at: datetime