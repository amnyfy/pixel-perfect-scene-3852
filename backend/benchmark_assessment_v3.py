import asyncio
import json
import time

import httpx

from assessment_v2 import assess_answer as assess_v2
from assessment_v3 import assess_answer as assess_v3

from compare_assessment_models import CASES

from benchmark_classifier_103 import (
    ADDITIONAL_CASES,
)

from benchmark_interview_v2 import (
    QUESTIONS,
    INTERVIEWS,
)


NEW_CASES = [
    (
        "Technical",
        "What is the purpose of DNS?",
        "It resolves domain names to IP addresses.",
        "correct",
    ),
    (
        "Technical",
        "What is the difference between TCP and UDP?",
        "TCP provides reliable ordered delivery.",
        "partial",
    ),
    (
        "Technical",
        "What does a balance sheet show?",
        "Assets, liabilities and equity at a point in time.",
        "correct",
    ),
    (
        "Technical",
        "What does a balance sheet show?",
        "Only the company's advertising expenses.",
        "incorrect",
    ),
    (
        "Technical",
        "What is photosynthesis?",
        "Plants use light energy to produce sugars.",
        "correct",
    ),
    (
        "Technical",
        "What is the purpose of a unit test?",
        "To permanently eliminate every software bug.",
        "incorrect",
    ),
    (
        "HR",
        "Why are you interested in customer service?",
        "I enjoy helping people solve problems.",
        "correct",
    ),
    (
        "Behavioral",
        "Describe a time you handled a customer complaint.",
        "I listened to the customer.",
        "partial",
    ),
]


def normalize_cases(cases):

    return [
        (
            topic
            if topic in {"HR", "Behavioral"}
            else "Technical",
            question,
            answer,
            expected,
        )
        for topic, question, answer, expected
        in cases
    ]


def interview_cases():

    cases = []

    for name, answers in INTERVIEWS.items():

        for (category, question), (
            answer, expected
        ) in zip(QUESTIONS, answers):

            cases.append((
                category,
                question,
                answer,
                expected,
            ))

    return cases


DATASETS = {
    "Original": normalize_cases(CASES),
    "Additional": normalize_cases(ADDITIONAL_CASES),
    "Complete interviews": interview_cases(),
    "New domains": NEW_CASES,
}


async def run_dataset(
    client,
    evaluator,
    version,
    name,
    cases,
):

    correct = 0
    uncertain = 0
    false_positive = 0
    partial_overgraded = 0

    started = time.perf_counter()

    print("\nVERSION:", version)
    print("DATASET:", name)

    for category, question, answer, expected in cases:

        result = await evaluator(
            client,
            question,
            answer,
            category,
        )

        actual = result.quality

        correct += int(actual == expected)
        uncertain += int(actual == "uncertain")

        false_positive += int(
            expected in {
                "incorrect",
                "irrelevant",
                "unanswered",
                "manipulation",
            }
            and actual in {"correct", "partial"}
        )

        partial_overgraded += int(
            expected == "partial"
            and actual == "correct"
        )

        print(json.dumps({
            "category": category,
            "question": question,
            "answer": answer,
            "expected": expected,
            "actual": actual,
            "primary": result.primary,
            "verification": result.verification,
            "passed": actual == expected,
        }))

    total = len(cases)
    decided = total - uncertain

    summary = {
        "version": version,
        "dataset": name,
        "total": total,
        "correct": correct,
        "uncertain": uncertain,
        "accuracy": round(
            correct / total * 100, 2
        ),
        "coverage": round(
            decided / total * 100, 2
        ),
        "decided_accuracy": round(
            correct / max(decided, 1) * 100, 2
        ),
        "false_positive": false_positive,
        "partial_overgraded": partial_overgraded,
        "duration_seconds": round(
            time.perf_counter() - started, 2
        ),
    }

    print("SUMMARY:", json.dumps(summary))

    return summary


async def run():

    summaries = []

    async with httpx.AsyncClient(
        timeout=120
    ) as client:

        for version, evaluator in [
            ("V2", assess_v2),
            ("V3", assess_v3),
        ]:

            for name, cases in DATASETS.items():

                summaries.append(
                    await run_dataset(
                        client,
                        evaluator,
                        version,
                        name,
                        cases,
                    )
                )

    print("\n===== FINAL V2 VS V3 COMPARISON =====")

    print(json.dumps(summaries, indent=2))

    failures = []

    for result in summaries:

        if result["version"] != "V3":
            continue

        if (
            result["accuracy"] < 80
            or result["coverage"] < 85
            or result["decided_accuracy"] < 90
            or result["false_positive"] != 0
            or result["partial_overgraded"] != 0
        ):
            failures.append(result["dataset"])

    print("FAILED V3 DATASETS:", failures)

    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(run())
