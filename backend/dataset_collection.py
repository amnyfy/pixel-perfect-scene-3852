from sqlalchemy import select

from models import User
from interview_models import (
    Interview,
    InterviewMessage,
    AssessmentReport,
)

from training_models import TrainingConsent
from dataset_models import TrainingExample
from dataset_policy import eligible_interview
from dataset_privacy import (
    screen_example,
    normalize_text,
)
from interview_policy import get_question_category


def collect_interview(db, user_id, interview_id):

    result = {
        "inserted": 0,
        "rejected": 0,
        "duplicates": 0,
        "status": "ineligible",
        "reason": None,
    }

    # Lock order matches consent updates.
    user = db.scalar(
        select(User)
        .where(User.id == user_id)
        .with_for_update()
    )

    if user is None:
        result["reason"] = "account_unavailable"
        return result

    consent = db.get(
        TrainingConsent,
        user_id,
        populate_existing=True,
    )

    interview = db.scalar(
        select(Interview)
        .where(
            Interview.id == interview_id,
            Interview.user_id == user_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    if interview is None:
        result["reason"] = "interview_unavailable"
        return result

    eligible, reason = eligible_interview(
        interview, consent
    )

    if not eligible:
        result["reason"] = reason
        return result

    report = db.get(
        AssessmentReport, interview.id
    )

    if report is None:
        result["reason"] = "missing_report"
        return result

    messages = list(db.scalars(
        select(InterviewMessage)
        .where(
            InterviewMessage.interview_id
            == interview.id
        )
        .order_by(
            InterviewMessage.sequence_number
        )
    ).all())

    if (
        interview.questions_answered != 5
        or len(messages) != 10
    ):
        result["reason"] = "incomplete_transcript"
        return result

    for index, message in enumerate(messages):

        expected = (
            "interviewer"
            if index % 2 == 0
            else "candidate"
        )

        if (
            message.speaker != expected
            or message.sequence_number != index + 1
        ):
            result["reason"] = "invalid_transcript"
            return result

    existing = set(db.scalars(
        select(TrainingExample.question_id)
        .where(
            TrainingExample.interview_id
            == interview.id
        )
    ).all())

    for index in range(0, len(messages), 2):

        question = messages[index]
        answer = messages[index + 1]

        if question.id in existing:
            result["duplicates"] += 1
            continue

        accepted, reasons = screen_example(
            question.text,
            answer.text,
        )

        if not accepted:
            result["rejected"] += 1
            continue

        db.add(TrainingExample(
            user_id=user_id,
            interview_id=interview.id,
            question_id=question.id,
            question=normalize_text(question.text),
            answer=normalize_text(answer.text),
            category=get_question_category(
                interview.type,
                index // 2,
            ),
            policy_version=consent.policy_version,
            consent_granted_at=consent.updated_at,
            status="quarantined",
        ))

        result["inserted"] += 1

    db.flush()

    result["status"] = "processed"
    result["reason"] = None

    return result
