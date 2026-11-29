import asyncio
import time

from main import Session, Turn, question
from interview_policy import get_question_category
from pydantic import ValidationError

JD = (
    "Python Backend Developer responsible for "
    "developing REST APIs using Python, FastAPI "
    "and PostgreSQL. Required skills include "
    "OOP, SQL, Git, teamwork and communication."
)


async def run():
    total = 0

    for interview_type in [
        "Technical",
        "HR",
        "Behavioral",
        "Mixed",
    ]:
        print("\n" + "=" * 60)
        print("INTERVIEW TYPE:", interview_type)
        print("=" * 60)

        history = []
        seen = set()

        for index in range(5):
            category = get_question_category(
                interview_type, index
            )

            started = time.monotonic()

            result = await question(
                Session(
                    jd=JD,
                    history=history,
                    difficulty="Intermediate",
                    interview_type=interview_type,
                )
            )

            text = result.question.strip()

            assert text
            assert text.casefold() not in seen

            seen.add(text.casefold())

            print(f"\nQ{index + 1} [{category}]")
            print(text)
            print(
                f"Generation time: "
                f"{time.monotonic() - started:.2f}s"
            )

            history.append(
                Turn(
                    question=text,
                    answer=(
                        "I would approach the problem "
                        "systematically and verify the results."
                    ),
                )
            )

            total += 1

        print(f"\nUnique questions: {len(seen)}/5")

    assert [
        get_question_category("Mixed", i)
        for i in range(5)
    ] == [
        "Technical",
        "Technical",
        "Behavioral",
        "Technical",
        "HR",
    ]

    print("\nPASS: Mixed interview sequence")

    try:
        Session(
            jd=JD,
            interview_type="Invalid",
        )
    except ValidationError:
        print("PASS: Invalid interview type rejected")
    else:
        raise AssertionError(
            "Invalid interview type accepted"
        )

    print(f"\nTotal questions generated: {total}/20")
    print("ALL INTERVIEW TYPE SMOKE TESTS PASSED")


asyncio.run(run())
