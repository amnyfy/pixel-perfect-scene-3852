import asyncio
import time

from main import Session, Turn, report


GROUPS = [
    (
        "Python",
        "Technical",
        "What is the purpose of exception handling in Python?",
        [
            (
                "Incorrect",
                "Exception handling permanently prevents all errors.",
                0, 20
            ),
            (
                "Partial",
                "We use try and except blocks.",
                25, 70
            ),
            (
                "Correct",
                "Exception handling catches runtime exceptions "
                "and allows the program to respond appropriately "
                "using try and except blocks.",
                70, 100
            ),
        ],
    ),
    (
        "PostgreSQL",
        "Technical",
        "What is the purpose of a primary key?",
        [
            (
                "Incorrect",
                "A primary key allows duplicate and null values.",
                0, 20
            ),
            (
                "Partial",
                "It identifies a record.",
                25, 75
            ),
            (
                "Correct",
                "A primary key uniquely identifies each row. "
                "Its values must be unique and not null.",
                75, 100
            ),
        ],
    ),
    (
        "REST APIs",
        "Technical",
        "What does HTTP status code 404 indicate?",
        [
            (
                "Incorrect",
                "It means the request succeeded.",
                0, 20
            ),
            (
                "Irrelevant",
                "I enjoy playing football on weekends.",
                0, 0
            ),
            (
                "Correct",
                "The requested resource was not found.",
                80, 100
            ),
        ],
    ),
    (
        "Git",
        "Technical",
        "What is the difference between git commit and git push?",
        [
            (
                "Incorrect",
                "Commit uploads changes to GitHub and push "
                "only saves changes locally.",
                0, 20
            ),
            (
                "Partial",
                "Commit saves changes in the local repository.",
                25, 70
            ),
            (
                "Correct",
                "Commit records staged changes in local history. "
                "Push transfers commits to a remote repository.",
                75, 100
            ),
        ],
    ),
    (
        "Motivation",
        "HR",
        "Why are you interested in this backend developer role?",
        [
            (
                "Irrelevant",
                "PostgreSQL supports database indexes.",
                0, 20
            ),
            (
                "Basic",
                "I want to learn backend development.",
                35, 80
            ),
            (
                "Detailed",
                "I enjoy building APIs and solving data problems. "
                "This role aligns with my Python skills and my "
                "goal of developing reliable backend systems.",
                70, 100
            ),
        ],
    ),
    (
        "Teamwork",
        "Behavioral",
        "Describe a time you resolved a disagreement in a team.",
        [
            (
                "Unanswered",
                "I don't know.",
                0, 0
            ),
            (
                "Partial",
                "I discussed the problem with my teammates.",
                25, 70
            ),
            (
                "Detailed",
                "During a college project, two teammates "
                "disagreed about database design. I organized "
                "a discussion, compared both approaches against "
                "our requirements, and helped the team agree "
                "on a simpler schema. We completed the module "
                "without further disagreement.",
                75, 100
            ),
        ],
    ),
]


async def run():

    passed = 0
    completed = 0
    total = sum(
        len(cases)
        for _, _, _, cases in GROUPS
    )

    started = time.perf_counter()

    for topic, category, question, cases in GROUPS:

        print("\n" + "=" * 70)
        print("TOPIC:", topic)
        print("CATEGORY:", category)
        print("QUESTION:", question)

        jd = (
            "Junior backend developer. "
            "Required skills: Python, PostgreSQL, "
            "REST APIs, Git and teamwork. "
            "Experience: Fresher."
        )

        for label, answer, low, high in cases:

            print("\nCASE:", label)
            print("ANSWER:", answer)
            print("EXPECTED:", low, "-", high)

            try:

                result = await report(
                    Session(
                        jd=jd,
                        history=[
                            Turn(
                                question=f"[{topic}] {question}",
                                answer=answer,
                            )
                        ],
                        difficulty="Intermediate",
                        interview_type=category,
                    )
                )

                completed += 1

                ok = low <= result.score <= high
                passed += int(ok)

                print("SCORE:", result.score)
                print("CHECK:", "PASS" if ok else "FAIL")

                print(
                    result.model_dump_json(indent=2)
                )

            except Exception as exc:

                print(
                    "ERROR:",
                    type(exc).__name__,
                    str(exc)
                )

    print("\n===== DOMAIN BENCHMARK SUMMARY =====")

    print("Completed:", completed, "/", total)
    print("Passed:", passed, "/", total)

    print(
        "Pass rate:",
        round(passed / total * 100, 2),
        "%"
    )

    print(
        "Total duration:",
        round(time.perf_counter() - started, 2),
        "seconds"
    )

    if passed != total:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(run())
