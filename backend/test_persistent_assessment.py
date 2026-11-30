import unittest

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from assessment_v2 import make_assessment

from persistent_assessment import (
    build_persistent_assessment,
)

from session_schemas import SavedReport


def turn(question, answer):

    return SimpleNamespace(
        question=question,
        answer=answer,
    )


class PersistentAssessmentTests(
    unittest.IsolatedAsyncioTestCase
):

    async def test_complete_assessment(self):

        history = [
            turn("Question one", "Answer one"),
            turn("Question two", "Answer two"),
        ]

        with patch(
            "persistent_assessment.assess_answer",
            new=AsyncMock(side_effect=[
                make_assessment(
                    "Question one", "correct"
                ),
                make_assessment(
                    "Question two", "partial"
                ),
            ]),
        ):

            result = await build_persistent_assessment(
                history, "Technical"
            )

        details = result["assessment_details"]

        self.assertIsNone(result["score"])
        self.assertEqual(details["status"], "complete")
        self.assertEqual(details["coverage_percent"], 100)
        self.assertEqual(details["score_min"], 47.5)
        self.assertEqual(details["score_max"], 82.5)

    async def test_uncertain_assessment(self):

        with patch(
            "persistent_assessment.assess_answer",
            new=AsyncMock(side_effect=[
                make_assessment("Q1", "correct"),
                make_assessment("Q2", "uncertain"),
            ]),
        ):

            result = await build_persistent_assessment(
                [
                    turn("Q1", "A1"),
                    turn("Q2", "A2"),
                ],
                "Technical",
            )

        details = result["assessment_details"]

        self.assertIsNone(result["score"])
        self.assertIsNone(details["score_min"])
        self.assertIsNone(details["score_max"])
        self.assertEqual(details["coverage_percent"], 50)
        self.assertEqual(details["status"], "incomplete")

    async def test_all_unanswered(self):

        result = await build_persistent_assessment(
            [
                turn("Q1", "I don't know."),
                turn("Q2", "I don't know."),
            ],
            "Technical",
        )

        details = result["assessment_details"]

        self.assertEqual(details["score_min"], 0)
        self.assertEqual(details["score_max"], 0)
        self.assertEqual(details["coverage_percent"], 100)

    async def test_question_order_preserved(self):

        with patch(
            "persistent_assessment.assess_answer",
            new=AsyncMock(side_effect=[
                make_assessment("Q1", "partial"),
                make_assessment("Q2", "correct"),
            ]),
        ):

            result = await build_persistent_assessment(
                [
                    turn("Q1", "A1"),
                    turn("Q2", "A2"),
                ],
                "Technical",
            )

        answers = result[
            "assessment_details"
        ]["answers"]

        self.assertEqual(
            [item["question"] for item in answers],
            ["Q1", "Q2"],
        )

    async def test_mixed_category_mapping(self):

        history = [
            turn(f"Q{i}", f"A{i}")
            for i in range(5)
        ]

        with patch(
            "persistent_assessment.assess_answer",
            new=AsyncMock(side_effect=[
                make_assessment(
                    item.question, "correct"
                )
                for item in history
            ]),
        ) as evaluator:

            await build_persistent_assessment(
                history, "Mixed"
            )

        categories = [
            call.args[3]
            for call in evaluator.await_args_list
        ]

        self.assertEqual(
            categories,
            [
                "Technical",
                "Technical",
                "Behavioral",
                "Technical",
                "HR",
            ],
        )


class ReportCompatibilityTests(unittest.TestCase):

    def test_legacy_report(self):

        report = SavedReport(
            score=85,
            strengths=[],
            improvements=[],
            not_assessed=[],
        )

        self.assertEqual(report.score, 85)
        self.assertIsNone(report.assessment_details)

    def test_nullable_report(self):

        report = SavedReport(
            score=None,
            strengths=[],
            improvements=[],
            not_assessed=[],
            assessment_details={
                "engine_version": "v2",
                "status": "incomplete",
            },
        )

        self.assertIsNone(report.score)

    def test_legacy_zero_preserved(self):

        report = SavedReport(
            score=0,
            strengths=[],
            improvements=[],
            not_assessed=[],
        )

        self.assertEqual(report.score, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
