import asyncio
import time
from collections import Counter

from main import Session, Turn, question
from main import get_interview_plan, is_duplicate
from adaptive_policy import get_saved_topic
from competency_policy import canonical_skill
from interview_policy import get_question_category
from question_quality import valid_question

JD = """
Role: Junior Python Backend Developer.

Required skills:
Python programming, FastAPI, PostgreSQL,
REST APIs, Git and object-oriented programming.

Responsibilities:
Develop backend services, validate API requests,
write database queries, debug application errors
and collaborate with development teams.

Experience: Fresher or 0-1 years.
"""

RESULTS = []


def record(name, passed):
    RESULTS.append((name, bool(passed)))
    print(f"{'PASS' if passed else 'FAIL'}: {name}")


async def run_interview(interview_type):
    print("\n" + "=" * 60)
    print("INTERVIEW TYPE:", interview_type)
    print("=" * 60)

    history = []
    topics = []
    durations = []

    for index in range(5):
        started = time.perf_counter()

        result = await question(
            Session(
                jd=JD,
                history=history,
                difficulty="Intermediate",
                interview_type=interview_type,
            )
        )

        elapsed = time.perf_counter() - started
        durations.append(elapsed)

        text = result.question
        topic = get_saved_topic(text)

        clean = text.split("]", 1)[-1].strip()

        category = get_question_category(
            interview_type, index
        )

        print(f"\nQuestion {index + 1}")
        print("Expected category:", category)
        print("Topic:", topic)
        print("Question:", clean)
        print("Latency:", round(elapsed, 2), "seconds")

        record(
            f"{interview_type} Q{index + 1} format",
            valid_question(clean)
        )

        record(
            f"{interview_type} Q{index + 1} distinct",
            not is_duplicate(text, history)
        )

        topics.append(topic or "unknown")

        history.append(
            Turn(
                question=text,
                answer="I don't know."
            )
        )

    print("\nTopic distribution:", dict(Counter(topics)))

    print(
        "Average latency:",
        round(sum(durations) / len(durations), 2),
        "seconds"
    )

    if interview_type == "Technical":
        record(
            "Technical competency coverage",
            len({
                canonical_skill(t)
                for t in topics
            }) == 5
        )

    return history


async def main():
    plan = await get_interview_plan(JD)

    print("===== JD ANALYSIS =====")
    print(plan.model_dump_json(indent=2))

    for interview_type in [
        "Technical",
        "HR",
        "Behavioral",
        "Mixed",
    ]:
        try:
            await run_interview(interview_type)

        except Exception as exc:
            print("ERROR:", type(exc).__name__, str(exc))
            record(
                f"{interview_type} execution",
                False
            )

    print("\n===== BENCHMARK SUMMARY =====")

    passed = sum(ok for _, ok in RESULTS)
    failed = len(RESULTS) - passed

    print("Total checks:", len(RESULTS))
    print("Passed:", passed)
    print("Failed:", failed)

    print("\nManual review required:")
    print("- Actual question category correctness")
    print("- Technical relevance and factual quality")
    print("- Appropriateness of question difficulty")

    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    asyncio.run(main())
