from pathlib import Path

import app.models  # noqa: F401

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.database.base import Base
from app.database.session import (
    SessionLocal,
    engine,
)
from app.repositories.sla_policy_repository import (
    seed_default_sla_policies,
)
from app.routers.buildings import (
    router as buildings_router,
)
from app.routers.dashboard import (
    router as dashboard_router,
)
from app.routers.incident_assignment import (
    router as incident_assignment_router,
)
from app.routers.incident_attachment import (
    router as incident_attachment_router,
)
from app.routers.incident_categories import (
    router as incident_categories_router,
)
from app.routers.incident_sla import (
    router as incident_sla_router,
)
from app.routers.incident_types import (
    router as incident_types_router,
)
from app.routers.incidents import (
    router as incidents_router,
)
from app.routers.notification import (
    router as notification_router,
)
from app.routers.portal_pages import (
    router as portal_pages_router,
)
from app.routers.report import (
    router as report_router,
)
from app.routers.resolution_types import (
    router as resolution_types_router,
)
from app.routers.service_mapping import (
    router as service_mapping_router,
)
from app.routers.sla_policy import (
    router as sla_policy_router,
)
from app.routers.technician_work_report import (
    router as technician_work_report_router,
)
from app.routers.technicians import (
    router as technicians_router,
)
from app.routers.tenants import (
    router as tenants_router,
)
from app.routers.units import (
    router as units_router,
)
from app.routers.vendors import (
    router as vendors_router,
)
from app.routers.portal_pages import router as portal_pages_router

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "app" / "static"

STATIC_DIR.mkdir(
    parents=True,
    exist_ok=True,
)

Base.metadata.create_all(
    bind=engine,
)

with SessionLocal() as db:
    seed_default_sla_policies(db)


app = FastAPI(
    title="TenantCare Enterprise",
    version="1.0.0",
)

app.mount(
    "/static",
    StaticFiles(
        directory=str(STATIC_DIR),
    ),
    name="static",
)

# HTML portal pages
app.include_router(portal_pages_router)

# Master APIs
app.include_router(buildings_router)
app.include_router(units_router)
app.include_router(tenants_router)
app.include_router(vendors_router)
app.include_router(technicians_router)
app.include_router(resolution_types_router)
app.include_router(incident_categories_router)
app.include_router(incident_types_router)
app.include_router(service_mapping_router)
app.include_router(sla_policy_router)

# Incident workflow APIs
app.include_router(incidents_router)
app.include_router(incident_attachment_router)
app.include_router(incident_assignment_router)
app.include_router(incident_sla_router)
app.include_router(technician_work_report_router)

# Analytics and enterprise APIs
app.include_router(dashboard_router)
app.include_router(report_router)
app.include_router(notification_router)


@app.get(
    "/health",
    tags=["System"],
)
def health_check():
    return {
        "status": "healthy",
        "application": "TenantCare Enterprise",
    }
