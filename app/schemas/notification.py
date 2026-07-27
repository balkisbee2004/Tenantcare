from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


RecipientType = Literal[
    "Admin",
    "Tenant",
    "Technician",
    "Vendor",
    "System",
]

NotificationChannel = Literal[
    "In-App",
    "Email",
    "WhatsApp",
    "SMS",
    "Push",
]

NotificationStatus = Literal[
    "Created",
    "Queued",
    "Sent",
    "Delivered",
    "Failed",
]


class NotificationBase(BaseModel):
    recipient_type: RecipientType

    recipient_id: int | None = Field(
        default=None,
        ge=1,
    )

    incident_id: int | None = Field(
        default=None,
        ge=1,
    )

    notification_type: str = Field(
        min_length=2,
        max_length=80,
    )

    title: str = Field(
        min_length=2,
        max_length=200,
    )

    message: str = Field(
        min_length=2,
        max_length=5000,
    )

    channel: NotificationChannel = "In-App"

    @field_validator(
        "notification_type",
        "title",
        "message",
    )
    @classmethod
    def clean_text(
        cls,
        value: str,
    ) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError(
                "Value cannot be empty."
            )

        return cleaned


class NotificationCreate(NotificationBase):
    pass


class NotificationUpdate(BaseModel):
    title: str | None = Field(
        default=None,
        min_length=2,
        max_length=200,
    )

    message: str | None = Field(
        default=None,
        min_length=2,
        max_length=5000,
    )

    channel: NotificationChannel | None = None

    status: NotificationStatus | None = None

    failure_reason: str | None = Field(
        default=None,
        max_length=500,
    )

    @field_validator(
        "title",
        "message",
        "failure_reason",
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


class NotificationResponse(NotificationBase):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    notification_number: str
    status: str
    is_read: bool

    read_at: datetime | None
    sent_at: datetime | None
    failure_reason: str | None

    created_at: datetime
    updated_at: datetime


class NotificationListResponse(BaseModel):
    total_records: int = Field(
        ge=0,
    )

    unread_count: int = Field(
        ge=0,
    )

    skip: int = Field(
        ge=0,
    )

    limit: int = Field(
        ge=1,
    )

    items: list[NotificationResponse]


class NotificationReadResponse(BaseModel):
    id: int
    notification_number: str
    is_read: bool
    read_at: datetime | None
    message: str


class MarkAllReadResponse(BaseModel):
    updated_count: int = Field(
        ge=0,
    )

    message: str


class NotificationDeleteResponse(BaseModel):
    message: str