import unittest

from pydantic import ValidationError

from assessment_classifier import (
    Classification,
    reconcile,
)


class ClassifierTests(unittest.TestCase):

    def test_correct_agreement(self):
        self.assertEqual(
            reconcile("correct", "correct"),
            "correct",
        )

    def test_incorrect_agreement(self):
        self.assertEqual(
            reconcile("incorrect", "incorrect"),
            "incorrect",
        )

    def test_partial_agreement(self):
        self.assertEqual(
            reconcile("partial", "partial"),
            "partial",
        )

    def test_irrelevant_agreement(self):
        self.assertEqual(
            reconcile("irrelevant", "irrelevant"),
            "irrelevant",
        )

    def test_disagreement(self):
        self.assertEqual(
            reconcile("correct", "incorrect"),
            "uncertain",
        )

    def test_partial_disagreement(self):
        self.assertEqual(
            reconcile("correct", "partial"),
            "uncertain",
        )

    def test_uncertainty_preserved(self):
        self.assertEqual(
            reconcile("correct", "uncertain"),
            "uncertain",
        )

    def test_uncertain_agreement(self):
        self.assertEqual(
            reconcile("uncertain", "uncertain"),
            "uncertain",
        )

    def test_valid_schema(self):
        result = Classification.model_validate({
            "quality": "correct"
        })

        self.assertEqual(result.quality, "correct")

    def test_invalid_classification(self):
        with self.assertRaises(ValidationError):
            Classification.model_validate({
                "quality": "excellent"
            })

    def test_extra_fields_rejected(self):
        with self.assertRaises(ValidationError):
            Classification.model_validate({
                "quality": "correct",
                "score": 100,
            })

    def test_missing_classification(self):
        with self.assertRaises(ValidationError):
            Classification.model_validate({})


if __name__ == "__main__":
    unittest.main(verbosity=2)
