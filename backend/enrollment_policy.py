"""Candidate self-enrollment policy."""

from pydantic import BaseModel, ConfigDict, StrictBool

POLICY_VERSION = "candidate-enrollment-v1"


class EnrollmentConsent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    consent: StrictBool
    policy_version: str


def validate_consent(request: EnrollmentConsent):
    if request.policy_version != POLICY_VERSION:
        raise ValueError("Review the current enrollment policy.")

    if request.consent is not True:
        raise ValueError("Explicit consent is required.")

    return True


def enrollment_status(record):
    if record is None:
        return "not_enrolled"

    if record["withdrawn_at"] is not None:
        return "withdrawn"

    if record["policy_version"] != POLICY_VERSION:
        return "consent_required"

    return "consent_recorded"
