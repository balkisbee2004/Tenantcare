from datetime import datetime

from pydantic import BaseModel, Field


class IncidentReportItem(BaseModel):
    incident_id: int
    ticket_number: str

    title: str
    description: str | None = None
    priority: str
    status: str

    incident_date: datetime | None = None
    created_at: datetime | None = None
    resolved_at: datetime | None = None

    tenant_id: int | None = None
    tenant_code: str | None = None
    tenant_name: str | None = None
    tenant_phone: str | None = None

    building_id: int | None = None
    building_code: str | None = None
    building_name: str | None = None

    unit_id: int | None = None
    unit_code: str | None = None
    unit_number: str | None = None

    category_id: int | None = None
    category_name: str | None = None

    incident_type_id: int | None = None
    incident_type_name: str | None = None

    assignment_id: int | None = None
    assignment_status: str | None = None

    technician_id: int | None = None
    technician_code: str | None = None
    technician_name: str | None = None

    vendor_id: int | None = None
    vendor_code: str | None = None
    vendor_name: str | None = None

    response_sla_status: str | None = None
    resolution_sla_status: str | None = None
    overall_sla_status: str | None = None

    response_breached: bool | None = None
    resolution_breached: bool | None = None


class IncidentReportResponse(BaseModel):
    total_records: int = Field(ge=0)
    skip: int = Field(ge=0)
    limit: int = Field(ge=1)
    items: list[IncidentReportItem]


class BuildingReportItem(BaseModel):
    building_id: int
    building_code: str | None = None
    building_name: str

    total_incidents: int = 0
    new_incidents: int = 0
    in_progress_incidents: int = 0
    resolved_incidents: int = 0
    emergency_incidents: int = 0
    sla_breached_incidents: int = 0


class BuildingReportResponse(BaseModel):
    items: list[BuildingReportItem]


class UnitReportItem(BaseModel):
    unit_id: int
    unit_code: str | None = None
    unit_number: str

    building_id: int | None = None
    building_name: str | None = None

    total_incidents: int = 0
    open_incidents: int = 0
    resolved_incidents: int = 0
    emergency_incidents: int = 0
    sla_breached_incidents: int = 0


class UnitReportResponse(BaseModel):
    items: list[UnitReportItem]


class TechnicianReportItem(BaseModel):
    technician_id: int
    technician_code: str | None = None
    technician_name: str

    vendor_id: int | None = None
    vendor_name: str | None = None

    total_assignments: int = 0
    accepted_assignments: int = 0
    declined_assignments: int = 0
    completed_assignments: int = 0
    resolved_incidents: int = 0
    sla_breached_incidents: int = 0


class TechnicianReportResponse(BaseModel):
    items: list[TechnicianReportItem]


class VendorReportItem(BaseModel):
    vendor_id: int
    vendor_code: str | None = None
    vendor_name: str

    total_technicians: int = 0
    total_assignments: int = 0
    completed_assignments: int = 0
    resolved_incidents: int = 0
    sla_breached_incidents: int = 0


class VendorReportResponse(BaseModel):
    items: list[VendorReportItem]


class SLAReportItem(BaseModel):
    sla_id: int
    incident_id: int
    ticket_number: str

    priority: str

    response_target_at: datetime
    resolution_target_at: datetime

    response_completed_at: datetime | None = None
    resolution_completed_at: datetime | None = None

    response_status: str
    resolution_status: str
    overall_status: str

    response_breached: bool
    resolution_breached: bool

    response_delay_minutes: int = 0
    resolution_delay_minutes: int = 0

    building_name: str | None = None
    unit_number: str | None = None
    technician_name: str | None = None
    vendor_name: str | None = None


class SLAReportResponse(BaseModel):
    total_records: int = Field(ge=0)
    items: list[SLAReportItem]