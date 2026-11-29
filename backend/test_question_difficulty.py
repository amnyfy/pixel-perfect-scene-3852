import asyncio
import time

from main import Session, question
from question_policy import get_fallback_questions
from pydantic import ValidationError

JD = (
    "Python Backend Developer responsible for "
    "developing REST APIs using Python, FastAPI "
    "and PostgreSQL. Required knowledge includes "
    "OOP, database transactions and Git."
)


async def run():
    for difficulty in [
        "Beginner",
        "Intermediate",
        "Advanced",
    ]:
        print("\n" + "=" * 55)
        print("DIFFICULTY:", difficulty)
        print("=" * 55)

        started = time.monotonic()

        result = await question(
            Session(
                jd=JD,
                history=[],
                difficulty=difficulty,
            )
        )

        assert result.question.strip()

        print("Question:", result.question)
        print(
            f"Generation time: "
            f"{time.monotonic() - started:.2f}s"
        )

        print("\nFallback example:")
        print(
            get_fallback_questions(
                "Python", difficulty
            )[0]
        )

    try:
        Session(
            jd=JD,
            difficulty="Invalid"
        )
    except ValidationError:
        print("\nPASS: Invalid difficulty rejected")
    else:
        raise AssertionError(
            "Invalid difficulty accepted"
        )

    print("\nALL DIFFICULTY SMOKE TESTS PASSED")


asyncio.run(run())
