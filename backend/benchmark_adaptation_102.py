import asyncio
import time

from main import Session, Turn, question
from main import get_interview_plan
from adaptive_policy import effective_difficulty

JD = """
Junior Python Developer.

Required skills: Python, object-oriented
programming, SQL, FastAPI and Git.

Responsibilities: Develop Python applications,
implement APIs and maintain database operations.
Experience: 0-1 years.
"""

INITIAL = (
    "[Python] What is the difference between "
    "a list and a tuple in Python?"
)

CASES = {
    "Unanswered": "I don't know.",

    "Incorrect":
        "Lists are immutable and tuples are mutable.",

    "Partial":
        "Lists are mutable.",

    "Strong":
        "Lists are mutable, while tuples are immutable. "
        "Tuples are hashable if all their elements "
        "are hashable.",
}


async def main():
    plan = await get_interview_plan(JD)

    print("===== JD SKILLS =====")
    print(plan.skills)

    for name, answer in CASES.items():
        print("\n" + "=" * 50)
        print("CASE:", name)
        print("Previous question:", INITIAL)
        print("Candidate answer:", answer)

        started = time.perf_counter()

        result = await question(
            Session(
                jd=JD,
                difficulty="Intermediate",
                interview_type="Technical",
                history=[
                    Turn(
                        question=INITIAL,
                        answer=answer
                    )
                ]
            )
        )

        print("Next question:", result.question)

        print(
            "Latency:",
            round(time.perf_counter() - started, 2),
            "seconds"
        )

    print("\n===== DIFFICULTY POLICY =====")

    for quality in [
        "unknown", "weak", "partial", "strong"
    ]:
        print(
            quality,
            "->",
            effective_difficulty(
                "Intermediate", quality
            )
        )

    print("\nADAPTIVE BENCHMARK COMPLETE")


if __name__ == "__main__":
    asyncio.run(main())
