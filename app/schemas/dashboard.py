from pydantic import BaseModel, ConfigDict, Field


class IncidentSummaryCards(BaseModel):
    total_incidents: int = 0
    new: int = 0
    awaiting_assignment: int = 0
    assigned: int = 0
    accepted: int = 0
    traveling: int = 0
    arrived: int = 0
    in_progress: int = 0
    paused: int = 0
    work_completed: int = 0
    pending_approval: int = 0
    resolved: int = 0
    closed: int = 0
    reopened: int = 0


class PrioritySummaryCards(BaseModel):
    emergency: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0


class TechnicianSummaryCards(BaseModel):
    total_technicians: int = 0
    available: int = 0
    busy: int = 0
    inactive: int = 0
    on_leave: int = 0


class VendorSummaryCards(BaseModel):
    total_vendors: int = 0
    active_vendors: int = 0
    inactive_vendors: int = 0


class PropertySummaryCards(BaseModel):
    total_buildings: int = 0
    active_buildings: int = 0
    inactive_buildings: int = 0

    total_units: int = 0
    occupied_units: int = 0
    vacant_units: int = 0
    maintenance_units: int = 0


class SLASummaryCards(BaseModel):
    total_sla_records: int = 0
    running: int = 0
    warning: int = 0
    within_sla: int = 0
    breached: int = 0
    response_breached: int = 0
    resolution_breached: int = 0


class DashboardSummaryResponse(BaseModel):
    incidents: IncidentSummaryCards
    priorities: PrioritySummaryCards
    technicians: TechnicianSummaryCards
    vendors: VendorSummaryCards
    properties: PropertySummaryCards
    sla: SLASummaryCards


class ChartItem(BaseModel):
    label: str
    value: int = Field(ge=0)


class ChartResponse(BaseModel):
    items: list[ChartItem]


class MonthlyTrendItem(BaseModel):
    month: str
    created: int = 0
    resolved: int = 0


class MonthlyTrendResponse(BaseModel):
    items: list[MonthlyTrendItem]


class TechnicianPerformanceItem(BaseModel):
    technician_id: int
    technician_name: str

    total_assignments: int = 0
    accepted_assignments: int = 0
    declined_assignments: int = 0
    completed_assignments: int = 0
    resolved_incidents: int = 0


class TechnicianPerformanceResponse(BaseModel):
    items: list[TechnicianPerformanceItem]


class VendorPerformanceItem(BaseModel):
    vendor_id: int
    vendor_name: str

    total_technicians: int = 0
    total_assignments: int = 0
    completed_assignments: int = 0
    resolved_incidents: int = 0


class VendorPerformanceResponse(BaseModel):
    items: list[VendorPerformanceItem]


class DashboardFilterOptions(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    building_id: int | None = None
    vendor_id: int | None = None
    technician_id: int | None = None
    category_id: int | None = None