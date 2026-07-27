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
from app.repositories.sla_policy_repository import (
    create_sla_policy,
    deactivate_sla_policy,
    get_sla_policies,
    get_sla_policy,
    get_sla_policy_by_priority,
    update_sla_policy,
)
from app.schemas.sla_policy import (
    SLAPolicyCreate,
    SLAPolicyResponse,
    SLAPolicyUpdate,
)


router = APIRouter(
    prefix="/api/sla-policies",
    tags=["SLA Policy Master"],
)


@router.post(
    "",
    response_model=SLAPolicyResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_sla_policy(
    data: SLAPolicyCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_sla_policy(
            db=db,
            data=data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    except SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=(
                status.HTTP_500_INTERNAL_SERVER_ERROR
            ),
            detail="Unable to create SLA policy.",
        ) from error


@router.get(
    "",
    response_model=list[SLAPolicyResponse],
)
def list_sla_policies(
    is_active: bool | None = Query(
        default=None,
    ),
    db: Session = Depends(get_db),
):
    return get_sla_policies(
        db=db,
        is_active=is_active,
    )


@router.get(
    "/priority/{priority}",
    response_model=SLAPolicyResponse,
)
def view_sla_policy_by_priority(
    priority: str,
    db: Session = Depends(get_db),
):
    policy = get_sla_policy_by_priority(
        db=db,
        priority=priority,
        active_only=False,
    )

    if policy is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="SLA policy not found.",
        )

    return policy


@router.get(
    "/{policy_id}",
    response_model=SLAPolicyResponse,
)
def view_sla_policy(
    policy_id: int,
    db: Session = Depends(get_db),
):
    policy = get_sla_policy(
        db=db,
        policy_id=policy_id,
    )

    if policy is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="SLA policy not found.",
        )

    return policy


@router.put(
    "/{policy_id}",
    response_model=SLAPolicyResponse,
)
def edit_sla_policy(
    policy_id: int,
    data: SLAPolicyUpdate,
    db: Session = Depends(get_db),
):
    policy = get_sla_policy(
        db=db,
        policy_id=policy_id,
    )

    if policy is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="SLA policy not found.",
        )

    try:
        return update_sla_policy(
            db=db,
            policy=policy,
            data=data,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    except SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=(
                status.HTTP_500_INTERNAL_SERVER_ERROR
            ),
            detail="Unable to update SLA policy.",
        ) from error


@router.delete(
    "/{policy_id}",
    response_model=SLAPolicyResponse,
)
def remove_sla_policy(
    policy_id: int,
    db: Session = Depends(get_db),
):
    policy = get_sla_policy(
        db=db,
        policy_id=policy_id,
    )

    if policy is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="SLA policy not found.",
        )

    try:
        return deactivate_sla_policy(
            db=db,
            policy=policy,
        )

    except SQLAlchemyError as error:
        db.rollback()

        raise HTTPException(
            status_code=(
                status.HTTP_500_INTERNAL_SERVER_ERROR
            ),
            detail="Unable to deactivate SLA policy.",
        ) from error