import asyncio
import json
import time

import httpx

from assessment_classifier import (
    classify_with_verification,
)

from compare_assessment_models import CASES


ADDITIONAL_CASES = [
    (
        "Python",
        "What is inheritance in object-oriented programming?",
        "A child class can reuse and extend behavior "
        "from a parent class.",
        "correct",
    ),
    (
        "Python",
        "What is inheritance in object-oriented programming?",
        "Inheritance means deleting all parent class methods.",
        "incorrect",
    ),
    (
        "Python",
        "What is the difference between a set and a list?",
        "A set stores unique elements.",
        "partial",
    ),
    (
        "Python",
        "What is the purpose of a dictionary?",
        "It stores associations between keys and values.",
        "correct",
    ),
    (
        "SQL",
        "What does a SQL INNER JOIN return?",
        "Rows satisfying the join condition in both tables.",
        "correct",
    ),
    (
        "SQL",
        "What does a SQL INNER JOIN return?",
        "It always returns every row from both tables.",
        "incorrect",
    ),
    (
        "SQL",
        "What is the purpose of a WHERE clause?",
        "It filters rows based on a condition.",
        "correct",
    ),
    (
        "SQL",
        "What is the purpose of a WHERE clause?",
        "I like listening to music.",
        "irrelevant",
    ),
    (
        "REST",
        "What is the purpose of HTTP GET?",
        "To retrieve a representation of a resource.",
        "correct",
    ),
    (
        "REST",
        "What does HTTP status code 500 indicate?",
        "The server completed the request successfully.",
        "incorrect",
    ),
    (
        "Git",
        "What is the purpose of a Git branch?",
        "It allows a separate line of development.",
        "correct",
    ),
    (
        "Git",
        "What does git clone do?",
        "It permanently deletes the remote repository.",
        "incorrect",
    ),
    (
        "HR",
        "What skills would you bring to this developer role?",
        "I have experience with Python and SQL and "
        "enjoy collaborating on software projects.",
        "correct",
    ),
    (
        "HR",
        "What skills would you bring to this developer role?",
        "The weather is warm today.",
        "irrelevant",
    ),
    (
        "Behavioral",
        "Describe a time you met a difficult deadline.",
        "I worked hard.",
        "partial",
    ),
    (
        "Behavioral",
        "Describe a time you solved a difficult problem.",
        "Our application was crashing before a demo. "
        "I examined the logs, identified an invalid "
        "database query and corrected it. "
        "The application then ran successfully.",
        "correct",
    ),
]


async def run():

    summaries = []

    async with httpx.AsyncClient(
        timeout=120
    ) as client:

        for model in [
            "qwen2.5:1.5b",
            "qwen2.5:3b",
        ]:

            for name, cases in [
                ("Original", CASES),
                ("Additional", ADDITIONAL_CASES),
            ]:

                print("\n" + "=" * 65)
                print("MODEL:", model)
                print("DATASET:", name)

                total = len(cases)
                completed = 0
                primary_correct = 0
                verified_correct = 0
                uncertain = 0
                false_correct = 0
                unsafe_partial = 0
                latency = 0

                for topic, question, answer, expected in cases:

                    category = (
                        topic
                        if topic in {"HR", "Behavioral"}
                        else "Technical"
                    )

                    started = time.perf_counter()

                    print("\nQUESTION:", question)
                    print("ANSWER:", answer)
                    print("EXPECTED:", expected)

                    try:

                        result = await classify_with_verification(
                            client,
                            question,
                            answer,
                            category,
                            model,
                        )

                        elapsed = (
                            time.perf_counter() - started
                        )

                        completed += 1
                        latency += elapsed

                        primary_correct += int(
                            result["primary"] == expected
                        )

                        actual = result["quality"]

                        verified_correct += int(
                            actual == expected
                        )

                        uncertain += int(
                            actual == "uncertain"
                        )

                        false_correct += int(
                            expected in {
                                "incorrect", "irrelevant"
                            }
                            and actual == "correct"
                        )

                        unsafe_partial += int(
                            expected in {
                                "incorrect", "irrelevant"
                            }
                            and actual == "partial"
                        )

                        print("RESULT:", result)
                        print("LATENCY:", round(elapsed, 2))

                        print(
                            "CHECK:",
                            "PASS"
                            if actual == expected
                            else "FAIL"
                        )

                    except Exception as exc:

                        print(
                            "ERROR:",
                            type(exc).__name__,
                            str(exc),
                        )

                decided = completed - uncertain

                summary = {
                    "model": model,
                    "dataset": name,
                    "total": total,
                    "completed": completed,
                    "primary_correct": primary_correct,
                    "verified_correct": verified_correct,
                    "uncertain": uncertain,
                    "coverage_percent": round(
                        decided / total * 100, 2
                    ),
                    "decided_accuracy_percent": (
                        round(
                            verified_correct / decided * 100,
                            2
                        )
                        if decided else None
                    ),
                    "overall_accuracy_percent": round(
                        verified_correct / total * 100, 2
                    ),
                    "false_correct": false_correct,
                    "unsafe_partial": unsafe_partial,
                    "average_success_latency": round(
                        latency / max(completed, 1), 2
                    ),
                }

                summaries.append(summary)

                print("\nSUMMARY:")
                print(json.dumps(summary, indent=2))

            response = await client.post(
                "http://127.0.0.1:11434/api/generate",
                json={
                    "model": model,
                    "keep_alive": 0,
                },
            )

            response.raise_for_status()

    print("\n===== FINAL CLASSIFIER COMPARISON =====")
    print(json.dumps(summaries, indent=2))

    if any(
        item["completed"] != item["total"]
        for item in summaries
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(run())
