import unittest

from datetime import (
    datetime,
    timedelta,
    timezone,
)
from uuid import uuid4

from sqlalchemy import select, delete, func

from database import SessionLocal
from models import User
from security import hash_password
from interview_models import (
    Interview,
    InterviewMessage,
    AssessmentReport,
)

from training_models import TrainingConsent
from training_policy import (
    POLICY_VERSION,
    ConsentUpdate,
)
from training_consent import update_consent

from dataset_models import TrainingExample
from dataset_collection import collect_interview


class DatasetCollectionTests(unittest.TestCase):

    def setUp(self):
        self.uid = str(uuid4())
        self.other_uid = str(uuid4())
        self.iid = str(uuid4())

        self.addCleanup(self.cleanup_accounts)

        now = datetime.now(timezone.utc)
        hashed = hash_password(str(uuid4()))

        with SessionLocal() as db:

            for uid in [self.uid, self.other_uid]:
                db.add(User(
                    id=uid,
                    name="Synthetic dataset test",
                    email=f"{uid}@example.invalid",
                    password_hash=hashed,
                ))

            db.flush()

            db.add(TrainingConsent(
                user_id=self.uid,
                enabled=True,
                policy_version=POLICY_VERSION,
                updated_at=now - timedelta(hours=1),
            ))

            db.add(Interview(
                id=self.iid,
                user_id=self.uid,
                role="Python Developer",
                type="Technical",
                difficulty="Intermediate",
                duration=15,
                scheduled_at=now,
                started_at=now - timedelta(minutes=10),
                status="completed",
                questions_answered=5,
                job_description=(
                    "Synthetic Python developer role."
                ),
            ))

            db.flush()

            for index in range(5):

                db.add(InterviewMessage(
                    interview_id=self.iid,
                    sequence_number=index * 2 + 1,
                    speaker="interviewer",
                    text=(
                        f"Explain Python concept "
                        f"number {index + 1}?"
                    ),
                ))

                db.add(InterviewMessage(
                    interview_id=self.iid,
                    sequence_number=index * 2 + 2,
                    speaker="candidate",
                    text="A synthetic technical answer.",
                ))

            db.add(AssessmentReport(
                interview_id=self.iid,
                score=None,
                strengths=[],
                improvements=[],
                not_assessed=[],
                assessment_details={
                    "provisional": True,
                },
            ))

            db.commit()

    def cleanup_accounts(self):
        with SessionLocal() as db:
            db.execute(
                delete(User).where(
                    User.id.in_([
                        self.uid,
                        self.other_uid,
                    ])
                )
            )
            db.commit()

    def collect(self, uid=None):
        with SessionLocal() as db:
            result = collect_interview(
                db,
                uid or self.uid,
                self.iid,
            )
            db.commit()
            return result

    def count(self):
        with SessionLocal() as db:
            return db.scalar(
                select(func.count())
                .select_from(TrainingExample)
                .where(
                    TrainingExample.user_id
                    == self.uid
                )
            )

    def test_collection(self):
        result = self.collect()

        self.assertEqual(result["inserted"], 5)
        self.assertEqual(self.count(), 5)

        with SessionLocal() as db:
            examples = db.scalars(
                select(TrainingExample).where(
                    TrainingExample.user_id
                    == self.uid
                )
            ).all()

            self.assertTrue(all(
                item.status == "quarantined"
                for item in examples
            ))

    def test_duplicate_prevention(self):
        self.collect()
        result = self.collect()

        self.assertEqual(result["inserted"], 0)
        self.assertEqual(result["duplicates"], 5)
        self.assertEqual(self.count(), 5)

    def test_account_isolation(self):
        result = self.collect(self.other_uid)

        self.assertEqual(result["inserted"], 0)
        self.assertEqual(self.count(), 0)

    def test_no_consent(self):
        with SessionLocal() as db:
            consent = db.get(
                TrainingConsent, self.uid
            )
            consent.enabled = False
            db.commit()

        self.assertEqual(
            self.collect()["reason"],
            "consent_inactive",
        )

    def test_retrospective_collection(self):
        with SessionLocal() as db:
            consent = db.get(
                TrainingConsent, self.uid
            )
            consent.updated_at = datetime.now(
                timezone.utc
            )
            db.commit()

        self.assertEqual(
            self.collect()["reason"],
            "interview_predates_consent",
        )

    def test_sensitive_answer_rejected(self):
        with SessionLocal() as db:
            message = db.scalar(
                select(InterviewMessage).where(
                    InterviewMessage.interview_id
                    == self.iid,
                    InterviewMessage.sequence_number
                    == 2,
                )
            )

            message.text = (
                "Contact example@example.invalid"
            )

            db.commit()

        result = self.collect()

        self.assertEqual(result["inserted"], 4)
        self.assertEqual(result["rejected"], 1)

    def test_withdrawal_deletes_examples(self):
        self.collect()

        self.assertEqual(self.count(), 5)

        with SessionLocal() as db:
            user = db.get(User, self.uid)

            response = update_consent(
                data=ConsentUpdate(
                    enabled=False,
                    policy_version=POLICY_VERSION,
                ),
                user=user,
                db=db,
            )

            self.assertFalse(response.enabled)

        self.assertEqual(self.count(), 0)
        self.assertEqual(
            self.collect()["inserted"], 0
        )

    def test_account_deletion_cascade(self):
        self.collect()

        with SessionLocal() as db:
            db.execute(
                delete(User).where(
                    User.id == self.uid
                )
            )
            db.commit()

        self.assertEqual(self.count(), 0)

    def test_interview_deletion_cascade(self):
        self.collect()

        with SessionLocal() as db:
            db.execute(
                delete(Interview).where(
                    Interview.id == self.iid
                )
            )
            db.commit()

        self.assertEqual(self.count(), 0)

    def test_incomplete_transcript(self):
        with SessionLocal() as db:
            db.execute(
                delete(InterviewMessage).where(
                    InterviewMessage.interview_id
                    == self.iid,
                    InterviewMessage.sequence_number
                    == 10,
                )
            )
            db.commit()

        self.assertEqual(
            self.collect()["reason"],
            "incomplete_transcript",
        )

    def test_missing_report(self):
        with SessionLocal() as db:
            db.execute(
                delete(AssessmentReport).where(
                    AssessmentReport.interview_id
                    == self.iid
                )
            )
            db.commit()

        self.assertEqual(
            self.collect()["reason"],
            "missing_report",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
