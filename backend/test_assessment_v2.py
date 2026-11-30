import unittest

from unittest.mock import AsyncMock, patch

import httpx

from assessment_v2 import (
    assess_answer,
    make_assessment,
    summarize_assessments,
)


class AssessmentPolicyTests(unittest.TestCase):

    def test_incorrect_range(self):
        result = make_assessment(
            "Question", "incorrect"
        )
        self.assertEqual(result.score_min, 0)
        self.assertEqual(result.score_max, 20)

    def test_partial_range(self):
        result = make_assessment(
            "Question", "partial"
        )
        self.assertEqual(result.score_min, 25)
        self.assertEqual(result.score_max, 65)

    def test_correct_range(self):
        result = make_assessment(
            "Question", "correct"
        )
        self.assertEqual(result.score_min, 70)
        self.assertEqual(result.score_max, 100)

    def test_uncertain_not_zero(self):
        result = make_assessment(
            "Question", "uncertain"
        )
        self.assertIsNone(result.score_min)
        self.assertIsNone(result.score_max)

    def test_five_question_summary(self):

        qualities = [
            "correct",
            "partial",
            "incorrect",
            "correct",
            "unanswered",
        ]

        result = summarize_assessments([
            make_assessment("Question", q)
            for q in qualities
        ])

        self.assertEqual(
            result["score_min"], 33
        )

        self.assertEqual(
            result["score_max"], 57
        )

        self.assertEqual(
            result["coverage_percent"], 100
        )

    def test_incomplete_summary(self):

        result = summarize_assessments([
            make_assessment("Q1", "correct"),
            make_assessment("Q2", "uncertain"),
        ])

        self.assertEqual(
            result["coverage_percent"], 50
        )

        self.assertIsNone(result["score_min"])
        self.assertIsNone(result["score_max"])

        self.assertEqual(
            result["status"], "incomplete"
        )

    def test_empty_summary(self):

        result = summarize_assessments([])

        self.assertEqual(
            result["status"], "incomplete"
        )

        self.assertIsNone(result["score_min"])


class AssessmentIntegrationTests(
    unittest.IsolatedAsyncioTestCase
):

    async def test_unanswered_skips_model(self):

        with patch(
            "assessment_v2.classify_with_verification",
            new=AsyncMock()
        ) as classifier:

            result = await assess_answer(
                None,
                "Explain Python lists.",
                "I don't know.",
            )

        self.assertEqual(
            result.quality, "unanswered"
        )

        classifier.assert_not_awaited()

    async def test_correct_model_routing(self):

        with patch(
            "assessment_v2.classify_with_verification",
            new=AsyncMock(return_value={
                "primary": "correct",
                "verification": "correct",
                "quality": "correct",
            })
        ) as classifier:

            result = await assess_answer(
                None,
                "What is HTTP GET?",
                "It retrieves a resource.",
            )

        self.assertEqual(
            result.quality, "correct"
        )

        self.assertEqual(
            classifier.call_args.args[-1],
            "qwen2.5:3b"
        )

    async def test_disagreement(self):

        with patch(
            "assessment_v2.classify_with_verification",
            new=AsyncMock(return_value={
                "primary": "correct",
                "verification": "incorrect",
                "quality": "uncertain",
            })
        ):

            result = await assess_answer(
                None,
                "Question",
                "Candidate response",
            )

        self.assertEqual(
            result.quality, "uncertain"
        )

        self.assertIsNone(result.score_min)

    async def test_service_failure(self):

        with patch(
            "assessment_v2.classify_with_verification",
            new=AsyncMock(
                side_effect=httpx.ConnectError(
                    "Service unavailable"
                )
            )
        ):

            result = await assess_answer(
                None,
                "Question",
                "Candidate response",
            )

        self.assertEqual(
            result.quality, "uncertain"
        )

    async def test_invalid_response(self):

        with patch(
            "assessment_v2.classify_with_verification",
            new=AsyncMock(
                side_effect=ValueError(
                    "Invalid JSON"
                )
            )
        ):

            result = await assess_answer(
                None,
                "Question",
                "Candidate response",
            )

        self.assertEqual(
            result.quality, "uncertain"
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
