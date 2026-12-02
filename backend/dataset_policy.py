from training_policy import consent_is_active


def eligible_interview(interview, consent):

    if not consent_is_active(consent):
        return False, "consent_inactive"

    if interview.user_id != consent.user_id:
        return False, "account_mismatch"

    if interview.status != "completed":
        return False, "interview_not_completed"

    if interview.started_at is None:
        return False, "missing_start_time"

    if consent.updated_at is None:
        return False, "missing_consent_time"

    if (
        interview.started_at.tzinfo is None
        or consent.updated_at.tzinfo is None
    ):
        return False, "invalid_timestamp"

    if interview.started_at < consent.updated_at:
        return False, "interview_predates_consent"

    return True, "eligible"
