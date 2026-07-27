from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session


def generate_code(
    db: Session,
    model: Any,
    code_column: Any,
    prefix: str,
) -> str:
    latest_code = db.execute(
        select(code_column)
        .order_by(model.id.desc())
        .limit(1)
    ).scalar_one_or_none()

    if latest_code is None:
        return f"{prefix}-001"

    try:
        current_number = int(
            str(latest_code).split("-")[-1]
        )
    except (ValueError, IndexError):
        current_number = 0

    return f"{prefix}-{current_number + 1:03d}"