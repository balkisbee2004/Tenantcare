from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

templates = Jinja2Templates(directory="app/templates")

router = APIRouter(tags=["Portal Pages"])


def render(request: Request, template: str, title: str):
    return templates.TemplateResponse(
        request=request,
        name=template,
        context={
            "page_title": title,
            "current_year": 2026,
        },
    )


@router.get("/", response_class=HTMLResponse)
async def landing(request: Request):
    return render(request, "landing.html", "TenantCare Enterprise")


# ---------------- Tenant ---------------- #

@router.get("/tenant", response_class=HTMLResponse)
async def tenant_portal(request: Request):
    return render(request, "tenant/portal.html", "Tenant Portal")


@router.get("/tenant/tickets", response_class=HTMLResponse)
async def tenant_tickets(request: Request):
    return render(request, "tenant/my_tickets.html", "My Tickets")


@router.get("/tenant/ticket/{ticket_id}", response_class=HTMLResponse)
async def tenant_ticket_details(request: Request, ticket_id: str):
    return templates.TemplateResponse(
        "tenant/ticket_details.html",
        {
            "request": request,
            "page_title": f"Ticket {ticket_id}",
            "ticket_id": ticket_id,
            "current_year": 2026,
        },
    )


# ---------------- Admin ---------------- #

@router.get("/admin/login", response_class=HTMLResponse)
async def admin_login(request: Request):
    return render(request, "admin/login.html", "Admin Login")


@router.get("/admin", response_class=HTMLResponse)
async def admin_dashboard(request: Request):
    return render(request, "admin/dashboard.html", "Admin Dashboard")


@router.get("/admin/raise-incident", response_class=HTMLResponse)
async def raise_incident(request: Request):
    return render(request, "admin/raise_incident.html", "Raise Incident")


@router.get("/admin/buildings-units", response_class=HTMLResponse)
async def buildings_units(request: Request):
    return render(request, "admin/buildings_units.html", "Buildings & Units")


@router.get("/admin/tenants", response_class=HTMLResponse)
async def tenants(request: Request):
    return render(request, "admin/tenants.html", "Tenant Management")


@router.get("/admin/technicians", response_class=HTMLResponse)
async def technicians(request: Request):
    return render(request, "admin/technicians.html", "Technician Management")


@router.get("/admin/vendors", response_class=HTMLResponse)
async def vendors(request: Request):
    return render(request, "admin/vendors.html", "Vendor Management")


@router.get("/admin/incidents", response_class=HTMLResponse)
async def incidents(request: Request):
    return render(request, "admin/incidents.html", "Incident Management")


# ---------------- Technician ---------------- #

@router.get("/technician/login", response_class=HTMLResponse)
async def technician_login(request: Request):
    return render(request, "technician/login.html", "Technician Login")


@router.get("/technician", response_class=HTMLResponse)
async def technician_dashboard(request: Request):
    return render(request, "technician/dashboard.html", "Technician Dashboard")


@router.get("/technician/assignments", response_class=HTMLResponse)
async def technician_assignments(request: Request):
    return render(request, "technician/assignments.html", "My Assignments")


@router.get("/technician/work-history", response_class=HTMLResponse)
async def technician_history(request: Request):
    return render(request, "technician/work_history.html", "Work History")


@router.get("/technician/profile", response_class=HTMLResponse)
async def technician_profile(request: Request):
    return render(request, "technician/profile.html", "My Profile")


# ---------------- Vendor ---------------- #

@router.get("/vendor/login", response_class=HTMLResponse)
async def vendor_login(request: Request):
    return render(request, "vendor/login.html", "Vendor Login")


@router.get("/vendor", response_class=HTMLResponse)
async def vendor_dashboard(request: Request):
    return render(request, "vendor/dashboard.html", "Vendor Dashboard")


@router.get("/vendor/technicians", response_class=HTMLResponse)
async def vendor_team(request: Request):
    return render(request, "vendor/technicians.html", "Maintenance Team")


@router.get("/vendor/reports", response_class=HTMLResponse)
async def vendor_reports(request: Request):
    return render(request, "vendor/reports.html", "Vendor Reports")


@router.get("/vendor/profile", response_class=HTMLResponse)
async def vendor_profile(request: Request):
    return render(request, "vendor/profile.html", "Vendor Profile")