import asyncio
import time

from main import Session, Turn, report


JD = """
Junior Python Backend Developer.

Required skills:
Python, OOP, SQL, FastAPI and Git.

Experience: Fresher or 0-2 years.
"""


QUESTIONS = [
    "[Python] What is the difference between a list and a tuple?",
    "[OOP] Explain encapsulation with an example.",
    "[SQL] What is the difference between INNER JOIN and LEFT JOIN?",
    "[FastAPI] How does FastAPI validate request data?",
    "[Git] What is the purpose of Git branching?",
]


PROFILES = {
    "Unanswered": [
        "I don't know."
    ] * 5,

    "Incorrect": [
        "Lists and tuples are exactly the same.",
        "Encapsulation means deleting objects.",
        "Both joins always return identical results.",
        "FastAPI does not validate any request data.",
        "Git branching permanently deletes the main branch.",
    ],

    "Average": [
        "Lists can change but tuples cannot.",
        "Encapsulation combines data and methods.",
        "INNER JOIN returns matching rows.",
        "FastAPI uses Pydantic.",
        "Branches help developers work separately.",
    ],

    "Strong": [
        (
            "Lists are mutable sequences, while tuples "
            "are immutable sequences. Lists are useful "
            "for changing collections, while tuples "
            "are suitable for fixed records."
        ),
        (
            "Encapsulation combines state and behavior "
            "inside an object and controls access to "
            "internal state. For example, a BankAccount "
            "class can expose deposit and withdraw methods "
            "instead of allowing unrestricted balance changes."
        ),
        (
            "INNER JOIN returns rows satisfying the join "
            "condition in both tables. LEFT JOIN preserves "
            "all rows from the left table and fills "
            "unmatched right-side columns with NULL."
        ),
        (
            "FastAPI uses Python type annotations and "
            "Pydantic models to parse and validate request "
            "data. Invalid request data normally produces "
            "a structured HTTP 422 response."
        ),
        (
            "Git branches are movable references to commits. "
            "Developers use branches to isolate changes "
            "before reviewing and merging them into "
            "the main development branch."
        ),
    ],
}


async def run():
    scores = {}

    for name, answers in PROFILES.items():
        print("\n" + "=" * 60)
        print("CANDIDATE PROFILE:", name)

        history = [
            Turn(question=q, answer=a)
            for q, a in zip(QUESTIONS, answers)
        ]

        started = time.monotonic()

        result = await report(
            Session(
                jd=JD,
                history=history,
                difficulty="Intermediate",
                interview_type="Technical",
            )
        )

        scores[name] = result.score

        print("SCORE:", result.score)
        print("STRENGTHS:", result.strengths)
        print("IMPROVEMENTS:", result.improvements)
        print("NOT ASSESSED:", result.not_assessed)

        print(
            "PROCESSING TIME:",
            round(time.monotonic() - started, 2),
            "seconds"
        )

        assert 0 <= result.score <= 100

    print("\n===== FINAL BENCHMARK =====")

    for name, score in scores.items():
        print(f"{name:15} {score}/100")

    assert scores["Unanswered"] == 0

    assert (
        scores["Incorrect"]
        < scores["Average"]
        < scores["Strong"]
    ), "FAIL: Candidate score ordering is incorrect"

    print("\nPASS: Unanswered candidate receives zero")
    print("PASS: Candidate performance correctly ranked")
    print("ASSESSMENT BENCHMARK PASSED")


asyncio.run(run())
