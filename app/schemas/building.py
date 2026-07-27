from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class BuildingBase(BaseModel):
    building_name: str = Field(
        min_length=2,
        max_length=150,
    )
    address: str | None = None
    city: str | None = Field(default=None, max_length=100)
    area: str | None = Field(default=None, max_length=100)
    is_active: bool = True


class BuildingCreate(BuildingBase):
    pass


class BuildingUpdate(BaseModel):
    building_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )
    address: str | None = None
    city: str | None = Field(default=None, max_length=100)
    area: str | None = Field(default=None, max_length=100)
    is_active: bool | None = None


class BuildingResponse(BuildingBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    building_code: str
    created_at: datetime
    updated_at: datetime