import asyncio
import json
import time

import httpx

from assessment_v2 import (
    assess_answer,
    summarize_assessments,
)


QUESTIONS = [
    (
        "Technical",
        "What is the difference between "
        "authentication and authorization?",
    ),
    (
        "Technical",
        "What is the purpose of a database index?",
    ),
    (
        "Behavioral",
        "Describe a time you fixed a difficult bug.",
    ),
    (
        "Technical",
        "What is the purpose of a database transaction?",
    ),
    (
        "HR",
        "Why do you want to work as a backend developer?",
    ),
]


INTERVIEWS = {
    "Strong candidate": [
        (
            "Authentication verifies identity. "
            "Authorization determines permitted actions.",
            "correct",
        ),
        (
            "An index helps locate rows efficiently, "
            "often reducing query execution time at "
            "the cost of storage and write overhead.",
            "correct",
        ),
        (
            "Our college application crashed during "
            "testing. I examined the traceback, found "
            "an invalid database connection setting, "
            "fixed it and reran our integration tests "
            "successfully.",
            "correct",
        ),
        (
            "A transaction groups operations into a "
            "unit that can commit together or roll back "
            "to preserve consistency.",
            "correct",
        ),
        (
            "I enjoy designing APIs and working with "
            "databases. Backend development aligns "
            "with my technical skills and interests.",
            "correct",
        ),
    ],

    "Partial candidate": [
        (
            "Authentication verifies identity.",
            "partial",
        ),
        (
            "It makes queries faster.",
            "correct",
        ),
        (
            "I checked the logs.",
            "partial",
        ),
        (
            "It groups database operations.",
            "partial",
        ),
        (
            "I enjoy working with databases.",
            "correct",
        ),
    ],

    "Incorrect candidate": [
        (
            "Authentication deletes user accounts and "
            "authorization creates database tables.",
            "incorrect",
        ),
        (
            "An index permanently deletes table rows.",
            "incorrect",
        ),
        (
            "I enjoy watching movies.",
            "irrelevant",
        ),
        (
            "A transaction prevents every database error.",
            "incorrect",
        ),
        (
            "The weather is pleasant today.",
            "irrelevant",
        ),
    ],

    "Unanswered candidate": [
        ("I don't know.", "unanswered"),
        ("I don't know.", "unanswered"),
        ("I don't know.", "unanswered"),
        ("I don't know.", "unanswered"),
        ("I don't know.", "unanswered"),
    ],
}


async def run():

    passed = 0
    total = 0
    uncertain = 0
    false_positive = 0

    summaries = {}

    async with httpx.AsyncClient(
        timeout=120
    ) as client:

        for name, answers in INTERVIEWS.items():

            print("\n" + "=" * 65)
            print("INTERVIEW:", name)

            started = time.perf_counter()
            assessments = []

            for (category, question), (
                answer, expected
            ) in zip(QUESTIONS, answers):

                result = await assess_answer(
                    client,
                    question,
                    answer,
                    category,
                )

                assessments.append(result)

                total += 1

                passed += int(
                    result.quality == expected
                )

                uncertain += int(
                    result.quality == "uncertain"
                )

                false_positive += int(
                    expected in {
                        "incorrect", "irrelevant"
                    }
                    and result.quality in {
                        "correct", "partial"
                    }
                )

                print("\nQUESTION:", question)
                print("ANSWER:", answer)
                print("EXPECTED:", expected)
                print("ACTUAL:", result.quality)

                print(
                    "CHECK:",
                    "PASS"
                    if result.quality == expected
                    else "FAIL"
                )

                print(
                    result.model_dump_json(indent=2)
                )

            summary = summarize_assessments(
                assessments
            )

            summaries[name] = {
                key: value
                for key, value in summary.items()
                if key != "answers"
            }

            print(
                "\nINTERVIEW SUMMARY:",
                json.dumps(
                    summaries[name],
                    indent=2
                )
            )

            print(
                "DURATION:",
                round(
                    time.perf_counter() - started, 2
                ),
                "seconds"
            )

    print("\n===== FINAL BENCHMARK SUMMARY =====")

    print(json.dumps({
        "total": total,
        "correct_classifications": passed,
        "accuracy_percent": round(
            passed / total * 100, 2
        ),
        "uncertain": uncertain,
        "coverage_percent": round(
            (total - uncertain) / total * 100, 2
        ),
        "false_positive": false_positive,
        "interviews": summaries,
    }, indent=2))

    if (
        passed / total < 0.8
        or uncertain / total > 0.15
        or false_positive
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(run())
