from collections import Counter

from sqlalchemy import select

from database import SessionLocal
from dataset_models import TrainingExample
from training_models import TrainingConsent
from interview_models import (
    Interview,
    InterviewMessage,
    AssessmentReport,
)

from dataset_policy import eligible_interview
from dataset_batch_quality import (
    screen_batch,
    MAX_BATCH_SIZE,
)
from dataset_privacy import normalize_text


def audit_dataset():

    with SessionLocal() as db:

        examples = list(db.scalars(
            select(TrainingExample)
            .where(
                TrainingExample.status == "quarantined"
            )
            .order_by(
                TrainingExample.created_at,
                TrainingExample.id,
            )
            .limit(MAX_BATCH_SIZE + 1)
        ).all())

        if len(examples) > MAX_BATCH_SIZE:
            raise RuntimeError(
                "Batch limit exceeded. "
                "Pagination is required."
            )

        eligible = []
        reasons = Counter()

        for example in examples:

            consent = db.get(
                TrainingConsent,
                example.user_id,
            )

            interview = db.get(
                Interview,
                example.interview_id,
            )

            if interview is None:
                reasons["missing_interview"] += 1
                continue

            allowed, reason = eligible_interview(
                interview,
                consent,
            )

            if not allowed:
                reasons[reason] += 1
                continue

            if (
                example.policy_version
                != consent.policy_version
                or example.consent_granted_at
                != consent.updated_at
            ):
                reasons["stale_consent"] += 1
                continue

            question = db.get(
                InterviewMessage,
                example.question_id,
            )

            if (
                question is None
                or question.interview_id
                != interview.id
                or question.speaker != "interviewer"
            ):
                reasons["invalid_question_source"] += 1
                continue

            answer = db.scalar(
                select(InterviewMessage)
                .where(
                    InterviewMessage.interview_id
                    == interview.id,
                    InterviewMessage.sequence_number
                    == question.sequence_number + 1,
                    InterviewMessage.speaker
                    == "candidate",
                )
            )

            if (
                answer is None
                or normalize_text(question.text)
                != example.question
                or normalize_text(answer.text)
                != example.answer
            ):
                reasons["source_content_mismatch"] += 1
                continue

            if db.get(
                AssessmentReport,
                interview.id,
            ) is None:
                reasons["missing_report"] += 1
                continue

            eligible.append(example)

        result = screen_batch(eligible)

        for rejected in result["rejected"]:
            reasons.update(rejected["reasons"])

        print("===== DATASET QUALITY AUDIT =====")
        print("Quarantined examples:", len(examples))
        print("Eligible examples:", len(eligible))
        print("Passed screening:", len(result["screened"]))
        print(
            "Rejected or ineligible:",
            len(examples) - len(result["screened"]),
        )

        print("Training approved: 0")

        for reason, count in sorted(reasons.items()):
            print(f"{reason}: {count}")

        print("No candidate content exported.")
        print("No database records modified.")
        print("No model training performed.")


if __name__ == "__main__":
    audit_dataset()
