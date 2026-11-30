import unittest

from unittest.mock import AsyncMock, patch

from assessment_intelligence import (
    ReferenceAnswer,
    IntelligentGrade,
    constrained_score,
)

import main


def make_grade(quality, **changes):

    data = {
        "quality": quality,
        "correctness": 40,
        "depth": 25,
        "relevance": 20,
        "clarity": 15,
        "strength": "",
        "strength_evidence": "",
        "improvement": "",
        "knowledge_gap": "",
    }

    data.update(changes)

    return IntelligentGrade(**data)


class ScoringTests(unittest.TestCase):

    def test_irrelevant_zero(self):
        self.assertEqual(
            constrained_score(
                make_grade("irrelevant")
            ), 0
        )

    def test_incorrect_cap(self):
        self.assertEqual(
            constrained_score(
                make_grade("incorrect")
            ), 20
        )

    def test_partial_cap(self):
        self.assertEqual(
            constrained_score(
                make_grade("partial")
            ), 65
        )

    def test_correct_rubric(self):
        self.assertEqual(
            constrained_score(
                make_grade(
                    "correct",
                    depth=10,
                    clarity=12,
                )
            ), 82
        )

    def test_strong_full_credit(self):
        self.assertEqual(
            constrained_score(
                make_grade("strong")
            ), 100
        )

    def test_no_correct_content(self):
        self.assertEqual(
            constrained_score(
                make_grade(
                    "partial",
                    correctness=0,
                )
            ), 0
        )

    def test_no_relevance(self):
        self.assertEqual(
            constrained_score(
                make_grade(
                    "correct",
                    relevance=0,
                )
            ), 0
        )

    def test_no_artificial_minimum(self):
        self.assertEqual(
            constrained_score(
                make_grade(
                    "partial",
                    correctness=5,
                    depth=0,
                    relevance=5,
                    clarity=5,
                )
            ), 15
        )


class IntegrationTests(unittest.IsolatedAsyncioTestCase):

    def session(self, answer):
        return main.Session(
            jd="Junior Python developer with Git skills.",
            interview_type="Technical",
            difficulty="Intermediate",
            history=[
                main.Turn(
                    question=(
                        "[Python] What is the difference "
                        "between lists and tuples?"
                    ),
                    answer=answer,
                )
            ],
        )

    def plan(self):
        return main.Analysis(
            role="Python Developer",
            skills=["Python", "Git"],
            responsibilities=["Develop applications"],
            experience="Fresher",
        )

    async def evaluate(self, answer, quality):
        classifier = AsyncMock(return_value={
            "quality": quality,
            "primary": quality,
            "verification": quality,
        })

        with patch.object(
            main,
            "get_interview_plan",
            new=AsyncMock(return_value=self.plan()),
        ), patch(
            "assessment_v2.classify_with_verification",
            new=classifier,
        ):
            result = await main.report(
                self.session(answer)
            )

        return result, classifier

    async def test_unanswered_no_grading(self):
        result, classifier = await self.evaluate(
            "I don't know.", "correct"
        )

        classifier.assert_not_awaited()

        self.assertIsNone(result.score)

        details = result.assessment_details

        self.assertEqual(details["score_min"], 0)
        self.assertEqual(details["score_max"], 0)
        self.assertEqual(details["coverage_percent"], 100)
        self.assertEqual(
            details["answers"][0]["quality"],
            "unanswered",
        )

    async def test_partial_range(self):
        result, classifier = await self.evaluate(
            "Lists are mutable.", "partial"
        )

        classifier.assert_awaited_once()

        self.assertIsNone(result.score)
        self.assertEqual(
            result.assessment_details["score_min"], 25
        )
        self.assertEqual(
            result.assessment_details["score_max"], 65
        )
        self.assertEqual(result.strengths, [])
        self.assertTrue(result.improvements)

    async def test_incorrect_strength_rejected(self):
        result, _ = await self.evaluate(
            "Lists are immutable.", "incorrect"
        )

        self.assertIsNone(result.score)
        self.assertEqual(
            result.assessment_details["score_min"], 0
        )
        self.assertEqual(
            result.assessment_details["score_max"], 20
        )
        self.assertEqual(result.strengths, [])

    async def test_correct_provisional_feedback(self):
        result, _ = await self.evaluate(
            "Lists are mutable and tuples are immutable.",
            "correct",
        )

        details = result.assessment_details

        self.assertIsNone(result.score)
        self.assertTrue(details["provisional"])
        self.assertEqual(details["score_min"], 70)
        self.assertEqual(details["score_max"], 100)

        self.assertEqual(len(result.strengths), 1)
        self.assertIn(
            details["answers"][0]["feedback"],
            result.strengths[0],
        )
        self.assertNotIn(
            "Invented quotation",
            " ".join(result.strengths),
        )

    async def test_uncertainty_withholds_range(self):
        result, _ = await self.evaluate(
            "Lists and tuples store items.",
            "uncertain",
        )

        details = result.assessment_details

        self.assertIsNone(result.score)
        self.assertIsNone(details["score_min"])
        self.assertIsNone(details["score_max"])
        self.assertEqual(details["status"], "incomplete")
        self.assertEqual(details["coverage_percent"], 0)
        self.assertEqual(details["uncertain_questions"], 1)
        self.assertEqual(result.strengths, [])

    async def test_unassessed_competency_preserved(self):
        result, _ = await self.evaluate(
            "Lists are mutable.", "partial"
        )

        self.assertEqual(result.not_assessed, ["Git"])

    async def test_report_preserves_question_and_feedback(self):
        result, _ = await self.evaluate(
            "Lists are mutable.", "partial"
        )

        details = result.assessment_details
        answer = details["answers"][0]

        self.assertEqual(details["engine_version"], "v2")
        self.assertEqual(
            details["assessment_model"], "qwen2.5:3b"
        )
        self.assertEqual(
            answer["question"],
            self.session("Example").history[0].question,
        )
        self.assertTrue(answer["feedback"])
        self.assertEqual(answer["quality"], "partial")

    async def test_classifier_failure_is_uncertain(self):
        import httpx

        with patch.object(
            main,
            "get_interview_plan",
            new=AsyncMock(return_value=self.plan()),
        ), patch(
            "assessment_v2.classify_with_verification",
            new=AsyncMock(
                side_effect=httpx.ConnectError(
                    "Simulated model outage"
                )
            ),
        ):
            result = await main.report(
                self.session("Lists are mutable.")
            )

        details = result.assessment_details

        self.assertIsNone(result.score)
        self.assertIsNone(details["score_min"])
        self.assertIsNone(details["score_max"])
        self.assertEqual(details["status"], "incomplete")
        self.assertEqual(
            details["answers"][0]["quality"],
            "uncertain",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
