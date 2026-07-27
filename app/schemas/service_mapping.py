from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.building import BuildingResponse
from app.schemas.incident_category import IncidentCategoryResponse
from app.schemas.vendor import VendorResponse


class ServiceMappingBase(BaseModel):
    category_id: int = Field(gt=0)
    vendor_id: int = Field(gt=0)
    building_id: int | None = Field(
        default=None,
        gt=0,
    )

    department: str = Field(
        min_length=2,
        max_length=100,
    )

    sla_hours: int = Field(
        default=24,
        ge=1,
        le=720,
    )

    auto_assign: bool = True

    priority_override: str | None = Field(
        default=None,
        max_length=30,
    )

    remarks: str | None = Field(
        default=None,
        max_length=2000,
    )

    is_active: bool = True


class ServiceMappingCreate(ServiceMappingBase):
    pass


class ServiceMappingUpdate(BaseModel):
    department: str | None = Field(
        default=None,
        min_length=2,
        max_length=100,
    )

    sla_hours: int | None = Field(
        default=None,
        ge=1,
        le=720,
    )

    auto_assign: bool | None = None

    priority_override: str | None = Field(
        default=None,
        max_length=30,
    )

    remarks: str | None = Field(
        default=None,
        max_length=2000,
    )

    is_active: bool | None = None


class ServiceMappingResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    mapping_code: str

    category_id: int
    vendor_id: int
    building_id: int | None

    department: str
    sla_hours: int
    auto_assign: bool
    priority_override: str | None
    remarks: str | None
    is_active: bool

    category: IncidentCategoryResponse
    vendor: VendorResponse
    building: BuildingResponse | None

    created_at: datetime
    updated_at: datetime