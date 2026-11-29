import asyncio
import time

from main import Session, Turn, question

CASES = [
    {
        "role": "Python Backend Developer",
        "jd": (
            "Junior Python Backend Developer. "
            "Required skills: Python, FastAPI, "
            "PostgreSQL, REST APIs, OOP and Git."
        ),
        "answer": "I don't know.",
    },
    {
        "role": "Frontend Developer",
        "jd": (
            "Frontend Developer with experience in "
            "React, TypeScript, CSS, accessibility, "
            "state management and REST API integration."
        ),
        "answer": "I don't know.",
    },
    {
        "role": "Data Analyst",
        "jd": (
            "Data Analyst responsible for SQL queries, "
            "Python pandas, Excel, data visualization, "
            "statistics and business reporting."
        ),
        "answer": "I don't know.",
    },
]


async def run():
    for case in CASES:
        print("\n" + "=" * 60)
        print("ROLE:", case["role"])
        print("=" * 60)

        history = []
        questions = set()

        for number in range(1, 6):
            started = time.monotonic()

            result = await question(
                Session(
                    jd=case["jd"],
                    history=history,
                )
            )

            data = (
                result.model_dump()
                if hasattr(result, "model_dump")
                else result
            )

            text = data["question"].strip()

            normalized = " ".join(
                text.lower().split()
            )

            duplicate = normalized in questions
            questions.add(normalized)

            elapsed = time.monotonic() - started

            print(f"\nQ{number}: {text}")
            print(f"Generation time: {elapsed:.2f}s")
            print(f"Exact duplicate: {duplicate}")

            history.append(
                Turn(
                    question=text,
                    answer=case["answer"],
                )
            )

        print(
            f"\nUnique questions: {len(questions)}/5"
        )


asyncio.run(run())
