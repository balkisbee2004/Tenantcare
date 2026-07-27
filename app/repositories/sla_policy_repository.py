from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.sla_policy import SLAPolicy
from app.schemas.sla_policy import (
    SLAPolicyCreate,
    SLAPolicyUpdate,
)


def generate_policy_code(priority: str) -> str:
    mapping = {
        "Emergency": "SLA-EMERGENCY",
        "High": "SLA-HIGH",
        "Medium": "SLA-MEDIUM",
        "Low": "SLA-LOW",
    }
    return mapping[priority]


def get_sla_policy(
    db: Session,
    policy_id: int,
) -> SLAPolicy | None:
    return db.get(
        SLAPolicy,
        policy_id,
    )


def get_sla_policy_by_priority(
    db: Session,
    priority: str,
    active_only: bool = True,
) -> SLAPolicy | None:

    query = (
        select(SLAPolicy)
        .where(
            SLAPolicy.priority == priority
        )
    )

    if active_only:
        query = query.where(
            SLAPolicy.is_active.is_(True)
        )

    return db.scalar(query)


def get_sla_policies(
    db: Session,
    is_active: bool | None = None,
) -> list[SLAPolicy]:

    query = select(SLAPolicy)

    if is_active is not None:
        query = query.where(
            SLAPolicy.is_active == is_active
        )

    query = query.order_by(
        SLAPolicy.priority
    )

    return list(
        db.scalars(query).all()
    )


def create_sla_policy(
    db: Session,
    data: SLAPolicyCreate,
) -> SLAPolicy:

    existing = get_sla_policy_by_priority(
        db=db,
        priority=data.priority,
        active_only=False,
    )

    if existing:
        raise ValueError(
            f"SLA policy for {data.priority} already exists."
        )

    policy = SLAPolicy(
        policy_code=generate_policy_code(
            data.priority
        ),
        **data.model_dump(),
    )

    db.add(policy)
    db.commit()
    db.refresh(policy)

    return policy


def update_sla_policy(
    db: Session,
    policy: SLAPolicy,
    data: SLAPolicyUpdate,
) -> SLAPolicy:

    values = data.model_dump(
        exclude_unset=True
    )

    response = values.get(
        "response_minutes",
        policy.response_minutes,
    )

    resolution = values.get(
        "resolution_minutes",
        policy.resolution_minutes,
    )

    if resolution < response:
        raise ValueError(
            "Resolution time cannot be less than response time."
        )

    for field, value in values.items():
        setattr(
            policy,
            field,
            value,
        )

    db.commit()
    db.refresh(policy)

    return policy


def deactivate_sla_policy(
    db: Session,
    policy: SLAPolicy,
) -> SLAPolicy:

    policy.is_active = False

    db.commit()
    db.refresh(policy)

    return policy


def seed_default_sla_policies(
    db: Session,
) -> None:

    defaults = [
        {
            "priority": "Emergency",
            "response_minutes": 15,
            "resolution_minutes": 120,
            "warning_percentage": 80,
            "description": "Emergency incidents",
        },
        {
            "priority": "High",
            "response_minutes": 60,
            "resolution_minutes": 480,
            "warning_percentage": 80,
            "description": "High priority incidents",
        },
        {
            "priority": "Medium",
            "response_minutes": 240,
            "resolution_minutes": 1440,
            "warning_percentage": 80,
            "description": "Medium priority incidents",
        },
        {
            "priority": "Low",
            "response_minutes": 480,
            "resolution_minutes": 4320,
            "warning_percentage": 80,
            "description": "Low priority incidents",
        },
    ]

    created = False

    for item in defaults:

        existing = get_sla_policy_by_priority(
            db=db,
            priority=item["priority"],
            active_only=False,
        )

        if existing is None:
            db.add(
                SLAPolicy(
                    policy_code=generate_policy_code(
                        item["priority"]
                    ),
                    **item,
                )
            )
            created = True

    if created:
        db.commit()