from sqlalchemy.orm import Session

from app.models.incident import Incident
from app.models.technician import Technician
from app.schemas.notification import NotificationCreate
from app.repositories.notification_repository import (
    create_notification,
    create_notifications,
)


def _ticket_number(
    incident: Incident,
) -> str:
    return (
        getattr(
            incident,
            "ticket_number",
            None,
        )
        or getattr(
            incident,
            "ticket_no",
            None,
        )
        or f"INC-{incident.id:06d}"
    )


def _tenant_id(
    incident: Incident,
) -> int | None:
    return getattr(
        incident,
        "tenant_id",
        None,
    )


def _technician_name(
    technician: Technician | None,
) -> str:
    if technician is None:
        return "Technician"

    return (
        getattr(
            technician,
            "technician_name",
            None,
        )
        or getattr(
            technician,
            "full_name",
            None,
        )
        or getattr(
            technician,
            "name",
            None,
        )
        or f"Technician {technician.id}"
    )


def notify_incident_created(
    db: Session,
    incident: Incident,
) -> list:
    ticket = _ticket_number(incident)

    records = [
        NotificationCreate(
            recipient_type="Admin",
            recipient_id=None,
            incident_id=incident.id,
            notification_type="Incident Created",
            title="New Incident Created",
            message=(
                f"New incident {ticket} has been created "
                f"with {incident.priority} priority."
            ),
            channel="In-App",
        ),
    ]

    tenant_id = _tenant_id(incident)

    if tenant_id is not None:
        records.append(
            NotificationCreate(
                recipient_type="Tenant",
                recipient_id=tenant_id,
                incident_id=incident.id,
                notification_type="Incident Created",
                title="Incident Registered",
                message=(
                    f"Your incident {ticket} has been "
                    "registered successfully."
                ),
                channel="In-App",
            )
        )

    return create_notifications(
        db=db,
        records=records,
        commit=False,
    )


def notify_assignment_created(
    db: Session,
    incident: Incident,
    technician: Technician,
) -> list:
    ticket = _ticket_number(incident)
    technician_name = _technician_name(
        technician
    )

    records = [
        NotificationCreate(
            recipient_type="Technician",
            recipient_id=technician.id,
            incident_id=incident.id,
            notification_type="Assignment Created",
            title="New Assignment",
            message=(
                f"Incident {ticket} has been assigned "
                "to you."
            ),
            channel="In-App",
        ),
        NotificationCreate(
            recipient_type="Admin",
            recipient_id=None,
            incident_id=incident.id,
            notification_type="Assignment Created",
            title="Technician Assigned",
            message=(
                f"Incident {ticket} was assigned to "
                f"{technician_name}."
            ),
            channel="In-App",
        ),
    ]

    tenant_id = _tenant_id(incident)

    if tenant_id is not None:
        records.append(
            NotificationCreate(
                recipient_type="Tenant",
                recipient_id=tenant_id,
                incident_id=incident.id,
                notification_type="Assignment Created",
                title="Technician Assigned",
                message=(
                    f"{technician_name} has been assigned "
                    f"to incident {ticket}."
                ),
                channel="In-App",
            )
        )

    return create_notifications(
        db=db,
        records=records,
        commit=False,
    )


def notify_assignment_accepted(
    db: Session,
    incident: Incident,
    technician: Technician,
) -> list:
    ticket = _ticket_number(incident)
    technician_name = _technician_name(
        technician
    )

    records = [
        NotificationCreate(
            recipient_type="Admin",
            recipient_id=None,
            incident_id=incident.id,
            notification_type="Assignment Accepted",
            title="Assignment Accepted",
            message=(
                f"{technician_name} accepted incident "
                f"{ticket}."
            ),
            channel="In-App",
        ),
    ]

    tenant_id = _tenant_id(incident)

    if tenant_id is not None:
        records.append(
            NotificationCreate(
                recipient_type="Tenant",
                recipient_id=tenant_id,
                incident_id=incident.id,
                notification_type="Assignment Accepted",
                title="Technician Accepted",
                message=(
                    f"{technician_name} accepted your "
                    f"incident {ticket}."
                ),
                channel="In-App",
            )
        )

    vendor_id = getattr(
        technician,
        "vendor_id",
        None,
    )

    if vendor_id is not None:
        records.append(
            NotificationCreate(
                recipient_type="Vendor",
                recipient_id=vendor_id,
                incident_id=incident.id,
                notification_type="Assignment Accepted",
                title="Assignment Accepted",
                message=(
                    f"{technician_name} accepted incident "
                    f"{ticket}."
                ),
                channel="In-App",
            )
        )

    return create_notifications(
        db=db,
        records=records,
        commit=False,
    )


def notify_assignment_declined(
    db: Session,
    incident: Incident,
    technician: Technician,
    reason: str | None = None,
) -> list:
    ticket = _ticket_number(incident)
    technician_name = _technician_name(
        technician
    )

    message = (
        f"{technician_name} declined incident {ticket}."
    )

    if reason:
        message += f" Reason: {reason.strip()}"

    records = [
        NotificationCreate(
            recipient_type="Admin",
            recipient_id=None,
            incident_id=incident.id,
            notification_type="Assignment Declined",
            title="Assignment Declined",
            message=message,
            channel="In-App",
        ),
    ]

    vendor_id = getattr(
        technician,
        "vendor_id",
        None,
    )

    if vendor_id is not None:
        records.append(
            NotificationCreate(
                recipient_type="Vendor",
                recipient_id=vendor_id,
                incident_id=incident.id,
                notification_type="Assignment Declined",
                title="Assignment Declined",
                message=message,
                channel="In-App",
            )
        )

    return create_notifications(
        db=db,
        records=records,
        commit=False,
    )


def notify_travel_started(
    db: Session,
    incident: Incident,
    technician: Technician,
) -> list:
    ticket = _ticket_number(incident)
    technician_name = _technician_name(
        technician
    )

    tenant_id = _tenant_id(incident)

    if tenant_id is None:
        return []

    return create_notifications(
        db=db,
        records=[
            NotificationCreate(
                recipient_type="Tenant",
                recipient_id=tenant_id,
                incident_id=incident.id,
                notification_type="Travel Started",
                title="Technician On The Way",
                message=(
                    f"{technician_name} is on the way for "
                    f"incident {ticket}."
                ),
                channel="In-App",
            )
        ],
        commit=False,
    )


def notify_technician_arrived(
    db: Session,
    incident: Incident,
    technician: Technician,
) -> list:
    ticket = _ticket_number(incident)
    technician_name = _technician_name(
        technician
    )

    tenant_id = _tenant_id(incident)

    if tenant_id is None:
        return []

    return create_notifications(
        db=db,
        records=[
            NotificationCreate(
                recipient_type="Tenant",
                recipient_id=tenant_id,
                incident_id=incident.id,
                notification_type="Technician Arrived",
                title="Technician Arrived",
                message=(
                    f"{technician_name} has arrived for "
                    f"incident {ticket}."
                ),
                channel="In-App",
            )
        ],
        commit=False,
    )


def notify_work_started(
    db: Session,
    incident: Incident,
    technician: Technician,
) -> list:
    ticket = _ticket_number(incident)
    technician_name = _technician_name(
        technician
    )

    records = [
        NotificationCreate(
            recipient_type="Admin",
            recipient_id=None,
            incident_id=incident.id,
            notification_type="Work Started",
            title="Work Started",
            message=(
                f"{technician_name} started work on "
                f"incident {ticket}."
            ),
            channel="In-App",
        ),
    ]

    tenant_id = _tenant_id(incident)

    if tenant_id is not None:
        records.append(
            NotificationCreate(
                recipient_type="Tenant",
                recipient_id=tenant_id,
                incident_id=incident.id,
                notification_type="Work Started",
                title="Work Started",
                message=(
                    f"Work has started for incident "
                    f"{ticket}."
                ),
                channel="In-App",
            )
        )

    return create_notifications(
        db=db,
        records=records,
        commit=False,
    )


def notify_work_completed(
    db: Session,
    incident: Incident,
    technician: Technician,
) -> list:
    ticket = _ticket_number(incident)
    technician_name = _technician_name(
        technician
    )

    records = [
        NotificationCreate(
            recipient_type="Admin",
            recipient_id=None,
            incident_id=incident.id,
            notification_type="Work Completed",
            title="Work Completed",
            message=(
                f"{technician_name} completed work on "
                f"incident {ticket}. Report approval is "
                "required."
            ),
            channel="In-App",
        ),
    ]

    tenant_id = _tenant_id(incident)

    if tenant_id is not None:
        records.append(
            NotificationCreate(
                recipient_type="Tenant",
                recipient_id=tenant_id,
                incident_id=incident.id,
                notification_type="Work Completed",
                title="Work Completed",
                message=(
                    f"Work for incident {ticket} has been "
                    "completed and is awaiting approval."
                ),
                channel="In-App",
            )
        )

    return create_notifications(
        db=db,
        records=records,
        commit=False,
    )


def notify_report_approved(
    db: Session,
    incident: Incident,
    technician: Technician | None,
) -> list:
    ticket = _ticket_number(incident)

    records = []

    tenant_id = _tenant_id(incident)

    if tenant_id is not None:
        records.append(
            NotificationCreate(
                recipient_type="Tenant",
                recipient_id=tenant_id,
                incident_id=incident.id,
                notification_type="Report Approved",
                title="Incident Resolved",
                message=(
                    f"Incident {ticket} has been resolved "
                    "successfully."
                ),
                channel="In-App",
            )
        )

    if technician is not None:
        records.append(
            NotificationCreate(
                recipient_type="Technician",
                recipient_id=technician.id,
                incident_id=incident.id,
                notification_type="Report Approved",
                title="Report Approved",
                message=(
                    f"Your work report for incident "
                    f"{ticket} has been approved."
                ),
                channel="In-App",
            )
        )

        vendor_id = getattr(
            technician,
            "vendor_id",
            None,
        )

        if vendor_id is not None:
            records.append(
                NotificationCreate(
                    recipient_type="Vendor",
                    recipient_id=vendor_id,
                    incident_id=incident.id,
                    notification_type="Report Approved",
                    title="Incident Resolved",
                    message=(
                        f"Incident {ticket} has been "
                        "resolved successfully."
                    ),
                    channel="In-App",
                )
            )

    if not records:
        return []

    return create_notifications(
        db=db,
        records=records,
        commit=False,
    )


def notify_report_returned(
    db: Session,
    incident: Incident,
    technician: Technician,
    reason: str | None,
) -> list:
    ticket = _ticket_number(incident)

    message = (
        f"Your report for incident {ticket} was returned."
    )

    if reason:
        message += f" Reason: {reason.strip()}"

    return create_notifications(
        db=db,
        records=[
            NotificationCreate(
                recipient_type="Technician",
                recipient_id=technician.id,
                incident_id=incident.id,
                notification_type="Report Returned",
                title="Report Returned",
                message=message,
                channel="In-App",
            )
        ],
        commit=False,
    )


def create_manual_notification(
    db: Session,
    data: NotificationCreate,
):
    return create_notification(
        db=db,
        data=data,
        commit=True,
    )