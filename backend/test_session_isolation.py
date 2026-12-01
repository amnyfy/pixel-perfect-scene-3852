import asyncio
import unittest

from unittest.mock import patch, AsyncMock
from fastapi import HTTPException

import main


JD = (
    "Backend developer required with "
    "Python and PostgreSQL experience."
)


def make_plan(skill):
    return {
        "role": "Backend Developer",
        "skills": [skill],
        "responsibilities": [
            "Develop backend services"
        ],
        "experience": "Fresher",
    }


class SessionIsolationTests(
    unittest.IsolatedAsyncioTestCase
):

    async def test_saved_plan_used(self):
        plan = await main.resolve_interview_plan(
            JD, make_plan("Python")
        )

        self.assertEqual(plan.skills, ["Python"])

    async def test_identical_jd_different_plans(self):
        first, second = await asyncio.gather(
            main.resolve_interview_plan(
                JD, make_plan("Python")
            ),
            main.resolve_interview_plan(
                JD, make_plan("PostgreSQL")
            ),
        )

        self.assertEqual(first.skills, ["Python"])
        self.assertEqual(second.skills, ["PostgreSQL"])

    async def test_saved_plan_bypasses_cache(self):
        with patch.object(
            main,
            "get_interview_plan",
            new_callable=AsyncMock,
        ) as cache:

            await main.resolve_interview_plan(
                JD, make_plan("Python")
            )

            cache.assert_not_awaited()

    async def test_saved_plan_does_not_write_cache(self):
        before = dict(main.analysis_cache)

        await main.resolve_interview_plan(
            JD, make_plan("Python")
        )

        self.assertEqual(
            before, dict(main.analysis_cache)
        )

    async def test_mutation_isolation(self):
        saved = make_plan("Python")

        first = await main.resolve_interview_plan(
            JD, saved
        )

        first.skills.append("Git")

        second = await main.resolve_interview_plan(
            JD, saved
        )

        self.assertEqual(second.skills, ["Python"])
        self.assertEqual(saved["skills"], ["Python"])

    async def test_invalid_saved_plan(self):
        with self.assertRaises(HTTPException) as result:
            await main.resolve_interview_plan(
                JD, {"invalid": True}
            )

        self.assertEqual(
            result.exception.status_code, 422
        )

    async def test_empty_skills_rejected(self):
        saved = make_plan("Python")
        saved["skills"] = []

        with self.assertRaises(HTTPException):
            await main.resolve_interview_plan(JD, saved)

    async def test_legacy_plan_fallback(self):
        expected = main.Analysis.model_validate(
            make_plan("Python")
        )

        with patch.object(
            main,
            "get_interview_plan",
            new_callable=AsyncMock,
            return_value=expected,
        ) as generate:

            result = await main.resolve_interview_plan(JD)

            self.assertEqual(result.skills, ["Python"])
            generate.assert_awaited_once_with(JD)

    async def test_competency_normalization(self):
        saved = make_plan("Python")
        saved["skills"] = [
            "Python", "Python Programming"
        ]

        result = await main.resolve_interview_plan(
            JD, saved
        )

        self.assertEqual(result.skills, ["Python"])

    async def test_concurrent_plan_resolution(self):
        skills = ["Python", "PostgreSQL"] * 25

        results = await asyncio.gather(*[
            main.resolve_interview_plan(
                JD, make_plan(skill)
            )
            for skill in skills
        ])

        for result, skill in zip(results, skills):
            self.assertEqual(result.skills, [skill])


if __name__ == "__main__":
    unittest.main()
