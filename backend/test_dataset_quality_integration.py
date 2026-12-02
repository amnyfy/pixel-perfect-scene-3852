import io
import unittest

from contextlib import redirect_stdout
from sqlalchemy import select

from database import SessionLocal
from dataset_models import TrainingExample
from audit_dataset_quality import audit_dataset

import test_dataset_collection


class QualityAuditIntegrationTests(unittest.TestCase):

    def setUp(self):
        self.fixture = test_dataset_collection.DatasetCollectionTests(
            "test_collection"
        )

        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()

    def audit(self):
        output = io.StringIO()

        with redirect_stdout(output):
            audit_dataset()

        return output.getvalue()

    def test_audit_with_synthetic_examples(self):
        self.fixture.collect()

        output = self.audit()

        self.assertIn(
            "Eligible examples: 5",
            output,
        )

        self.assertIn(
            "Passed screening: 3",
            output,
        )

        self.assertIn(
            "Training approved: 0",
            output,
        )

        self.assertNotIn(
            "A synthetic technical answer.",
            output,
        )

        self.assertEqual(
            self.fixture.count(),
            5,
        )

    def test_modified_source_detected(self):
        self.fixture.collect()

        with SessionLocal() as db:

            example = db.scalar(
                select(TrainingExample)
                .where(
                    TrainingExample.user_id
                    == self.fixture.uid
                )
            )

            example.answer = (
                "A modified synthetic response."
            )

            db.commit()

        output = self.audit()

        self.assertIn(
            "source_content_mismatch: 1",
            output,
        )

    def test_audit_does_not_approve_examples(self):
        self.fixture.collect()
        self.audit()

        with SessionLocal() as db:

            examples = db.scalars(
                select(TrainingExample)
                .where(
                    TrainingExample.user_id
                    == self.fixture.uid
                )
            ).all()

            self.assertTrue(all(
                example.status == "quarantined"
                for example in examples
            ))


if __name__ == "__main__":
    unittest.main(verbosity=2)
