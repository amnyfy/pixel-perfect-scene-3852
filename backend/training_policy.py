from pydantic import (
    BaseModel,
    ConfigDict,
    StrictBool,
    Field,
)
from datetime import datetime


POLICY_VERSION = "1.0"

POLICY_NOTICE = (
    "Participation in InterviewAI model improvement "
    "is optional. If enabled, eligible future interview "
    "questions and answers may be selected for privacy "
    "filtering and model improvement. Participation does "
    "not affect access to interviews or assessments. "
    "You may withdraw consent for future use. "
    "Withdrawal does not automatically remove information "
    "already incorporated into trained model weights. "
    "Camera frames, authentication credentials and "
    "proctoring observations are excluded."
)


class ConsentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enabled: StrictBool

    policy_version: str = Field(
        min_length=1,
        max_length=30,
    )


class ConsentResponse(BaseModel):
    enabled: bool
    policy_version: str
    accepted_policy_version: str | None = None
    updated_at: datetime | None = None
    notice: str


def consent_is_active(consent) -> bool:
    return bool(
        consent is not None
        and consent.enabled is True
        and consent.policy_version == POLICY_VERSION
    )


def serialize_consent(consent):
    return ConsentResponse(
        enabled=consent_is_active(consent),
        policy_version=POLICY_VERSION,
        accepted_policy_version=(
            consent.policy_version if consent else None
        ),
        updated_at=(
            consent.updated_at if consent else None
        ),
        notice=POLICY_NOTICE,
    )
