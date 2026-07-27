from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


AttachmentType = Literal[
    "Issue Photo",
    "Supporting Document",
    "Other",
]


class IncidentAttachmentResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    incident_id: int

    attachment_type: str

    original_filename: str
    stored_filename: str
    file_path: str

    content_type: str | None
    file_size: int | None

    caption: str | None

    uploaded_by_role: str
    uploaded_by_name: str
    uploaded_at: datetime


class IncidentAttachmentUpdate(BaseModel):
    attachment_type: AttachmentType | None = None

    caption: str | None = Field(
        default=None,
        max_length=1000,
    )

    @field_validator("caption")
    @classmethod
    def clean_caption(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned = value.strip()

        return cleaned or None