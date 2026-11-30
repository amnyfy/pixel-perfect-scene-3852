import unittest
from unittest.mock import patch

import main


JD = """
Junior backend developer required.
Skills: Python, Python Programming,
PostgreSQL, Postgres, FastAPI and Git.
"""


def make_plan():
    return main.Analysis(
        role="Junior Backend Developer",
        skills=[
            "Python",
            "Python Programming",
            "PostgreSQL",
            "Postgres",
            "FastAPI",
            "Git",
        ],
        responsibilities=["Develop backend services"],
        experience="Fresher",
    )


class IntegrationTests(unittest.IsolatedAsyncioTestCase):

    async def test_hr_category_recovery(self):

        async def fake_generate(schema, instruction, data):
            return main.Question(
                question=(
                    "How would you debug an HTTP 500 error?"
                )
            )

        with patch.object(
            main,
            "get_interview_plan",
            return_value=make_plan()
        ), patch.object(
            main,
            "generate",
            side_effect=fake_generate
        ):
            result = await main.question(
                main.Session(
                    jd=JD,
                    history=[],
                    difficulty="Intermediate",
                    interview_type="HR",
                )
            )

        self.assertEqual(
            result.question,
            "[Motivation] What interests you about this role?"
        )

    async def test_alias_coverage(self):

        async def fake_generate(schema, instruction, data):

            if schema is main.Question:
                self.assertEqual(
                    data["assigned_skill"],
                    "PostgreSQL"
                )

                return main.Question(
                    question=(
                        "How would you create an index in Postgres?"
                    )
                )

            raise AssertionError("Unexpected model request")

        with patch.object(
            main,
            "get_interview_plan",
            return_value=make_plan()
        ), patch.object(
            main,
            "generate",
            side_effect=fake_generate
        ):
            result = await main.question(
                main.Session(
                    jd=JD,
                    history=[
                        main.Turn(
                            question=(
                                "[Python Programming] "
                                "What is a Python list?"
                            ),
                            answer="I don't know."
                        )
                    ],
                    difficulty="Intermediate",
                    interview_type="Technical",
                )
            )

        self.assertTrue(
            result.question.startswith("[PostgreSQL]")
        )

    async def test_partial_answer_followup(self):

        async def fake_generate(schema, instruction, data):

            if schema is main.AnswerSignal:
                return main.AnswerSignal(
                    quality="partial",
                    knowledge_gap="Tuple immutability",
                )

            self.assertTrue(data["follow_up"])

            self.assertEqual(
                data["assigned_skill"],
                "Python"
            )

            self.assertEqual(
                data["knowledge_gap"],
                "Tuple immutability"
            )

            return main.Question(
                question=(
                    "Why might a Python tuple be preferred "
                    "when data should remain unchanged?"
                )
            )

        with patch.object(
            main,
            "get_interview_plan",
            return_value=make_plan()
        ), patch.object(
            main,
            "generate",
            side_effect=fake_generate
        ):
            result = await main.question(
                main.Session(
                    jd=JD,
                    history=[
                        main.Turn(
                            question=(
                                "[Python] What is the difference "
                                "between a list and a tuple in Python?"
                            ),
                            answer="Lists are mutable."
                        )
                    ],
                    difficulty="Intermediate",
                    interview_type="Technical",
                )
            )

        self.assertTrue(
            result.question.startswith("[Python]")
        )

    async def test_saved_plan_restoration(self):

        main.analysis_cache.pop(JD, None)

        try:
            main.restore_saved_interview_plan(
                JD,
                make_plan().model_dump()
            )

            with patch.object(
                main,
                "generate",
                side_effect=AssertionError(
                    "Saved plan should avoid regeneration"
                )
            ):
                plan = await main.get_interview_plan(JD)

            self.assertEqual(
                plan.skills,
                [
                    "Python",
                    "PostgreSQL",
                    "FastAPI",
                    "Git"
                ]
            )

        finally:
            main.analysis_cache.pop(JD, None)


if __name__ == "__main__":
    unittest.main(verbosity=2)
