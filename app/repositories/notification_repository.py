from datetime import datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.notification import Notification
from app.schemas.notification import (
    NotificationCreate,
    NotificationUpdate,
)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def generate_notification_number(
    db: Session,
) -> str:
    latest_id = db.scalar(
        select(func.max(Notification.id))
    ) or 0

    return f"NTF-{latest_id + 1:06d}"


def get_notification(
    db: Session,
    notification_id: int,
) -> Notification | None:
    return db.get(
        Notification,
        notification_id,
    )


def get_notification_by_number(
    db: Session,
    notification_number: str,
) -> Notification | None:
    return db.scalar(
        select(Notification).where(
            Notification.notification_number
            == notification_number
        )
    )


def create_notification(
    db: Session,
    data: NotificationCreate,
    commit: bool = True,
) -> Notification:
    notification = Notification(
        notification_number=(
            generate_notification_number(db)
        ),
        **data.model_dump(),
    )

    db.add(notification)
    db.flush()

    if commit:
        try:
            db.commit()
            db.refresh(notification)

        except Exception:
            db.rollback()
            raise

    return notification


def create_notifications(
    db: Session,
    records: list[NotificationCreate],
    commit: bool = True,
) -> list[Notification]:
    notifications: list[Notification] = []

    for data in records:
        notification = Notification(
            notification_number=(
                generate_notification_number(db)
            ),
            **data.model_dump(),
        )

        db.add(notification)
        db.flush()
        notifications.append(notification)

    if commit:
        try:
            db.commit()

            for notification in notifications:
                db.refresh(notification)

        except Exception:
            db.rollback()
            raise

    return notifications


def get_notifications(
    db: Session,
    recipient_type: str | None = None,
    recipient_id: int | None = None,
    incident_id: int | None = None,
    notification_type: str | None = None,
    channel: str | None = None,
    notification_status: str | None = None,
    is_read: bool | None = None,
    skip: int = 0,
    limit: int = 100,
) -> dict:
    filters = []

    if recipient_type:
        filters.append(
            func.lower(Notification.recipient_type)
            == recipient_type.lower()
        )

    if recipient_id is not None:
        filters.append(
            Notification.recipient_id == recipient_id
        )

    if incident_id is not None:
        filters.append(
            Notification.incident_id == incident_id
        )

    if notification_type:
        filters.append(
            func.lower(Notification.notification_type)
            == notification_type.lower()
        )

    if channel:
        filters.append(
            func.lower(Notification.channel)
            == channel.lower()
        )

    if notification_status:
        filters.append(
            func.lower(Notification.status)
            == notification_status.lower()
        )

    if is_read is not None:
        filters.append(
            Notification.is_read == is_read
        )

    count_query = select(
        func.count(Notification.id)
    )

    unread_query = select(
        func.count(Notification.id)
    ).where(
        Notification.is_read.is_(False)
    )

    data_query = select(Notification)

    if filters:
        count_query = count_query.where(*filters)
        unread_query = unread_query.where(*filters)
        data_query = data_query.where(*filters)

    total_records = int(
        db.scalar(count_query) or 0
    )

    unread_count = int(
        db.scalar(unread_query) or 0
    )

    items = list(
        db.scalars(
            data_query
            .order_by(
                Notification.created_at.desc(),
                Notification.id.desc(),
            )
            .offset(skip)
            .limit(limit)
        ).all()
    )

    return {
        "total_records": total_records,
        "unread_count": unread_count,
        "skip": skip,
        "limit": limit,
        "items": items,
    }


def get_recipient_notifications(
    db: Session,
    recipient_type: str,
    recipient_id: int | None,
    is_read: bool | None = None,
    skip: int = 0,
    limit: int = 100,
) -> dict:
    return get_notifications(
        db=db,
        recipient_type=recipient_type,
        recipient_id=recipient_id,
        is_read=is_read,
        skip=skip,
        limit=limit,
    )


def update_notification(
    db: Session,
    notification: Notification,
    data: NotificationUpdate,
) -> Notification:
    values = data.model_dump(
        exclude_unset=True,
    )

    for field, value in values.items():
        setattr(
            notification,
            field,
            value,
        )

    if notification.status == "Sent":
        notification.sent_at = (
            notification.sent_at or utc_now()
        )

    try:
        db.commit()
        db.refresh(notification)

    except Exception:
        db.rollback()
        raise

    return notification


def mark_notification_read(
    db: Session,
    notification: Notification,
) -> Notification:
    if not notification.is_read:
        notification.is_read = True
        notification.read_at = utc_now()

        try:
            db.commit()
            db.refresh(notification)

        except Exception:
            db.rollback()
            raise

    return notification


def mark_all_notifications_read(
    db: Session,
    recipient_type: str,
    recipient_id: int | None,
) -> int:
    conditions = [
        func.lower(Notification.recipient_type)
        == recipient_type.lower(),
        Notification.is_read.is_(False),
    ]

    if recipient_id is None:
        conditions.append(
            Notification.recipient_id.is_(None)
        )
    else:
        conditions.append(
            Notification.recipient_id
            == recipient_id
        )

    result = db.execute(
        update(Notification)
        .where(*conditions)
        .values(
            is_read=True,
            read_at=utc_now(),
        )
    )

    try:
        db.commit()

    except Exception:
        db.rollback()
        raise

    return int(
        result.rowcount or 0
    )


def delete_notification(
    db: Session,
    notification: Notification,
) -> None:
    try:
        db.delete(notification)
        db.commit()

    except Exception:
        db.rollback()
        raise