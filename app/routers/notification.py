from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.notification_repository import (
    delete_notification,
    get_notification,
    get_notifications,
    get_recipient_notifications,
    mark_all_notifications_read,
    mark_notification_read,
    update_notification,
)
from app.schemas.notification import (
    MarkAllReadResponse,
    NotificationCreate,
    NotificationDeleteResponse,
    NotificationListResponse,
    NotificationReadResponse,
    NotificationResponse,
    NotificationUpdate,
)
from app.services.notification_service import (
    create_manual_notification,
)


router = APIRouter(
    prefix="/api/notifications",
    tags=["Notifications"],
)


def notification_database_error(
    db: Session,
    error: Exception,
    message: str,
) -> None:
    db.rollback()

    raise HTTPException(
        status_code=(
            status.HTTP_500_INTERNAL_SERVER_ERROR
        ),
        detail=message,
    ) from error


@router.post(
    "",
    response_model=NotificationResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_notification(
    data: NotificationCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_manual_notification(
            db=db,
            data=data,
        )

    except SQLAlchemyError as error:
        notification_database_error(
            db=db,
            error=error,
            message="Unable to create notification.",
        )


@router.get(
    "",
    response_model=NotificationListResponse,
)
def list_notifications(
    recipient_type: str | None = Query(
        default=None,
        max_length=30,
    ),
    recipient_id: int | None = Query(
        default=None,
        ge=1,
    ),
    incident_id: int | None = Query(
        default=None,
        ge=1,
    ),
    notification_type: str | None = Query(
        default=None,
        max_length=80,
    ),
    channel: str | None = Query(
        default=None,
        max_length=30,
    ),
    notification_status: str | None = Query(
        default=None,
        max_length=30,
    ),
    is_read: bool | None = Query(
        default=None,
    ),
    skip: int = Query(
        default=0,
        ge=0,
    ),
    limit: int = Query(
        default=100,
        ge=1,
        le=500,
    ),
    db: Session = Depends(get_db),
):
    try:
        return get_notifications(
            db=db,
            recipient_type=recipient_type,
            recipient_id=recipient_id,
            incident_id=incident_id,
            notification_type=notification_type,
            channel=channel,
            notification_status=(
                notification_status
            ),
            is_read=is_read,
            skip=skip,
            limit=limit,
        )

    except SQLAlchemyError as error:
        notification_database_error(
            db=db,
            error=error,
            message="Unable to retrieve notifications.",
        )


@router.get(
    "/recipient/{recipient_type}/{recipient_id}",
    response_model=NotificationListResponse,
)
def list_recipient_notifications(
    recipient_type: str,
    recipient_id: int,
    is_read: bool | None = Query(
        default=None,
    ),
    skip: int = Query(
        default=0,
        ge=0,
    ),
    limit: int = Query(
        default=100,
        ge=1,
        le=500,
    ),
    db: Session = Depends(get_db),
):
    try:
        return get_recipient_notifications(
            db=db,
            recipient_type=recipient_type,
            recipient_id=recipient_id,
            is_read=is_read,
            skip=skip,
            limit=limit,
        )

    except SQLAlchemyError as error:
        notification_database_error(
            db=db,
            error=error,
            message=(
                "Unable to retrieve recipient "
                "notifications."
            ),
        )


@router.get(
    "/{notification_id}",
    response_model=NotificationResponse,
)
def view_notification(
    notification_id: int,
    db: Session = Depends(get_db),
):
    notification = get_notification(
        db=db,
        notification_id=notification_id,
    )

    if notification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found.",
        )

    return notification


@router.put(
    "/{notification_id}",
    response_model=NotificationResponse,
)
def edit_notification(
    notification_id: int,
    data: NotificationUpdate,
    db: Session = Depends(get_db),
):
    notification = get_notification(
        db=db,
        notification_id=notification_id,
    )

    if notification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found.",
        )

    try:
        return update_notification(
            db=db,
            notification=notification,
            data=data,
        )

    except SQLAlchemyError as error:
        notification_database_error(
            db=db,
            error=error,
            message="Unable to update notification.",
        )


@router.put(
    "/{notification_id}/read",
    response_model=NotificationReadResponse,
)
def read_notification(
    notification_id: int,
    db: Session = Depends(get_db),
):
    notification = get_notification(
        db=db,
        notification_id=notification_id,
    )

    if notification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found.",
        )

    try:
        notification = mark_notification_read(
            db=db,
            notification=notification,
        )

        return {
            "id": notification.id,
            "notification_number": (
                notification.notification_number
            ),
            "is_read": notification.is_read,
            "read_at": notification.read_at,
            "message": (
                "Notification marked as read."
            ),
        }

    except SQLAlchemyError as error:
        notification_database_error(
            db=db,
            error=error,
            message=(
                "Unable to mark notification as read."
            ),
        )


@router.put(
    "/read-all/{recipient_type}/{recipient_id}",
    response_model=MarkAllReadResponse,
)
def read_all_notifications(
    recipient_type: str,
    recipient_id: int,
    db: Session = Depends(get_db),
):
    try:
        updated_count = (
            mark_all_notifications_read(
                db=db,
                recipient_type=recipient_type,
                recipient_id=recipient_id,
            )
        )

        return {
            "updated_count": updated_count,
            "message": (
                f"{updated_count} notifications marked "
                "as read."
            ),
        }

    except SQLAlchemyError as error:
        notification_database_error(
            db=db,
            error=error,
            message=(
                "Unable to mark all notifications "
                "as read."
            ),
        )


@router.delete(
    "/{notification_id}",
    response_model=NotificationDeleteResponse,
)
def remove_notification(
    notification_id: int,
    db: Session = Depends(get_db),
):
    notification = get_notification(
        db=db,
        notification_id=notification_id,
    )

    if notification is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found.",
        )

    try:
        delete_notification(
            db=db,
            notification=notification,
        )

        return {
            "message": (
                "Notification deleted successfully."
            )
        }

    except SQLAlchemyError as error:
        notification_database_error(
            db=db,
            error=error,
            message="Unable to delete notification.",
        )