from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)
from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from auth import get_current_user
from database import get_db
from models import User

from training_models import (
    TrainingConsent,
    TrainingConsentEvent,
)

from training_policy import (
    POLICY_VERSION,
    ConsentUpdate,
    ConsentResponse,
    serialize_consent,
)


router = APIRouter(
    prefix="/api/training",
    tags=["Training Consent"],
)


@router.get(
    "/consent",
    response_model=ConsentResponse,
)
def get_consent(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    consent = db.get(
        TrainingConsent, user.id
    )

    return serialize_consent(consent)


@router.put(
    "/consent",
    response_model=ConsentResponse,
)
def update_consent(
    data: ConsentUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if (
        data.enabled
        and data.policy_version != POLICY_VERSION
    ):
        raise HTTPException(
            409,
            "Review the current consent policy.",
        )

    # Serialize concurrent changes for this account.
    locked_user = db.scalar(
        select(User)
        .where(User.id == user.id)
        .with_for_update()
    )

    if locked_user is None:
        raise HTTPException(
            401, "Account unavailable."
        )

    consent = db.get(
        TrainingConsent,
        user.id,
        populate_existing=True,
    )

    # Remove unused training examples
    # in the same transaction as withdrawal.
    if not data.enabled:
        from dataset_models import TrainingExample

        db.execute(
            delete(TrainingExample).where(
                TrainingExample.user_id == user.id
            )
        )

    if consent is None and not data.enabled:
        db.commit()
        return serialize_consent(None)

    if (
        consent is not None
        and consent.enabled == data.enabled
        and (
            not data.enabled
            or consent.policy_version == POLICY_VERSION
        )
    ):
        response = serialize_consent(consent)
        db.commit()
        return response

    now = datetime.now(timezone.utc)

    if consent is None:
        consent = TrainingConsent(
            user_id=user.id,
            enabled=data.enabled,
            policy_version=POLICY_VERSION,
            updated_at=now,
        )
        db.add(consent)

    else:
        consent.enabled = data.enabled

        if data.enabled:
            consent.policy_version = POLICY_VERSION

        consent.updated_at = now

    db.add(
        TrainingConsentEvent(
            user_id=user.id,
            enabled=data.enabled,
            policy_version=consent.policy_version,
            created_at=now,
        )
    )

    db.commit()

    return serialize_consent(consent)
