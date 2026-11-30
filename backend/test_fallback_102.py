import unittest
from unittest.mock import patch

from fastapi import HTTPException

import main


class FallbackTests(unittest.IsolatedAsyncioTestCase):

    async def test_generation_failure(self):

        jd = (
            "Python developer required with Python "
            "programming and backend development skills."
        )

        plan = main.Analysis(
            role="Python Developer",
            skills=["Python"],
            responsibilities=["Develop backend services"],
            experience="Fresher"
        )

        async def unavailable(*args, **kwargs):
            raise HTTPException(
                status_code=502,
                detail="Simulated model failure"
            )

        with patch.object(
            main,
            "get_interview_plan",
            return_value=plan
        ):
            with patch.object(
                main,
                "generate",
                side_effect=unavailable
            ):
                result = await main.question(
                    main.Session(
                        jd=jd,
                        history=[],
                        difficulty="Intermediate",
                        interview_type="Technical"
                    )
                )

        self.assertTrue(
            result.question.startswith("[Python]")
        )

        self.assertGreater(
            len(result.question),
            20
        )

        print("Recovered question:", result.question)


if __name__ == "__main__":
    unittest.main(verbosity=2)
