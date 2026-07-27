from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


SLAPriority = Literal[
    "Emergency",
    "High",
    "Medium",
    "Low",
]


class SLAPolicyBase(BaseModel):
    priority: SLAPriority

    response_minutes: int = Field(
        gt=0,
        le=525600,
    )

    resolution_minutes: int = Field(
        gt=0,
        le=525600,
    )

    warning_percentage: int = Field(
        default=80,
        ge=1,
        le=100,
    )

    description: str | None = Field(
        default=None,
        max_length=500,
    )

    is_active: bool = True

    @field_validator("description")
    @classmethod
    def validate_description(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        value = value.strip()

        return value or None

    @model_validator(mode="after")
    def validate_times(self):
        if self.resolution_minutes < self.response_minutes:
            raise ValueError(
                "Resolution time cannot be less than response time."
            )

        return self


class SLAPolicyCreate(SLAPolicyBase):
    pass


class SLAPolicyUpdate(BaseModel):
    response_minutes: int | None = Field(
        default=None,
        gt=0,
    )

    resolution_minutes: int | None = Field(
        default=None,
        gt=0,
    )

    warning_percentage: int | None = Field(
        default=None,
        ge=1,
        le=100,
    )

    description: str | None = Field(
        default=None,
        max_length=500,
    )

    is_active: bool | None = None

    @field_validator("description")
    @classmethod
    def validate_description(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        value = value.strip()

        return value or None

    @model_validator(mode="after")
    def validate_times(self):
        if (
            self.response_minutes is not None
            and self.resolution_minutes is not None
            and self.resolution_minutes < self.response_minutes
        ):
            raise ValueError(
                "Resolution time cannot be less than response time."
            )

        return self


class SLAPolicyResponse(SLAPolicyBase):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    policy_code: str
    created_at: datetime
    updated_at: datetime