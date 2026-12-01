import asyncio
import json
import time
from uuid import uuid4
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select

from database import SessionLocal
from models import User

from interview_models import (
    Interview,
    InterviewMessage,
    AssessmentReport,
)

from interview_sessions import (
    complete_interview,
    get_report,
    get_session,
)


JD = (
    "Junior Python backend developer responsible "
    "for Python programming, SQL databases, "
    "REST APIs, authentication and object oriented "
    "software development."
)

ANALYSIS = {
    "role": "Junior Python Backend Developer",
    "skills": [
        "Python",
        "SQL",
        "REST APIs",
        "OOP",
        "FastAPI",
    ],
    "responsibilities": [
        "Develop backend applications",
        "Maintain database integrations",
    ],
    "experience": "Entry level",
}

HISTORY = [
    (
        "[Python] What is the difference between "
        "a list and a tuple in Python?",
        "Lists are mutable while tuples are immutable."
    ),
    (
        "[SQL] What does an SQL JOIN do?",
        "It combines rows from related tables "
        "using a matching condition."
    ),
    (
        "[REST APIs] What is the purpose of "
        "the HTTP GET method?",
        "GET permanently deletes server records."
    ),
    (
        "[OOP] What is encapsulation?",
        "It combines data and methods."
    ),
    (
        "[FastAPI] What is dependency injection?",
        "I don't know."
    ),
]


async def main():
    interview_id = str(uuid4())
    fixture_created = False

    print("===== LIVE ASSESSMENT PERSISTENCE =====")

    try:
        with SessionLocal() as db:
            users = list(db.scalars(
                select(User).limit(2)
            ).all())

            if not users:
                raise RuntimeError(
                    "No registered test account available."
                )

            owner_id = users[0].id

            other_id = (
                users[1].id
                if len(users) > 1
                else None
            )

            now = datetime.now(timezone.utc)

            fixture = Interview(
                id=interview_id,
                user_id=owner_id,
                role="TEST: Assessment Persistence",
                type="Technical",
                difficulty="Intermediate",
                duration=15,
                scheduled_at=now,
                started_at=now,
                status="scheduled",
                job_description=JD,
                jd_analysis=ANALYSIS,
                questions_answered=5,
            )

            db.add(fixture)
            db.flush()

            sequence = 1

            for question, answer in HISTORY:
                for speaker, text in (
                    ("interviewer", question),
                    ("candidate", answer),
                ):
                    db.add(InterviewMessage(
                        interview_id=interview_id,
                        speaker=speaker,
                        text=text,
                        sequence_number=sequence,
                    ))
                    sequence += 1

            db.commit()
            fixture_created = True

        print("PASS: Synthetic interview created")
        print("Fixture ID:", interview_id)

        with SessionLocal() as db:
            owner = db.get(User, owner_id)

            try:
                get_report(interview_id, owner, db)
            except HTTPException as exc:
                assert exc.status_code == 404
            else:
                raise AssertionError(
                    "Unexpected existing report"
                )

            print("PASS: Report unavailable before completion")

        print("\n===== REAL REPORT GENERATION =====")

        start = time.perf_counter()

        with SessionLocal() as db:
            owner = db.get(User, owner_id)

            result = await complete_interview(
                interview_id,
                owner,
                db,
            )

            elapsed = time.perf_counter() - start

            assert result.status == "completed"
            assert result.questionsAnswered == 5
            assert result.report is not None
            assert result.report.score is None

            original_report = result.report.model_dump(
                mode="json"
            )

            print("PASS: Interview completed")
            print(
                "Generation seconds:",
                round(elapsed, 3)
            )

        print("\n===== INDEPENDENT DATABASE READ =====")

        with SessionLocal() as db:
            interview = db.get(
                Interview, interview_id
            )

            saved = db.get(
                AssessmentReport, interview_id
            )

            assert interview.status == "completed"
            assert interview.score is None
            assert saved is not None
            assert saved.score is None

            details = saved.assessment_details

            assert isinstance(details, dict)
            assert details["engine_version"] == "v2"
            assert details["provisional"] is True
            assert details["total_questions"] == 5
            assert len(details["answers"]) == 5

            assert (
                details["scored_questions"]
                + details["uncertain_questions"]
                == 5
            )

            assert [
                item["question"]
                for item in details["answers"]
            ] == [
                question
                for question, _ in HISTORY
            ]

            expected_coverage = (
                details["scored_questions"] / 5 * 100
            )

            assert (
                details["coverage_percent"]
                == expected_coverage
            )

            if details["uncertain_questions"]:
                assert details["status"] == "incomplete"
                assert details["score_min"] is None
                assert details["score_max"] is None
            else:
                assert details["status"] == "complete"
                assert (
                    0 <= details["score_min"]
                    <= details["score_max"] <= 100
                )

            assert (
                details["answers"][-1]["quality"]
                == "unanswered"
            )

            assert (
                details["answers"][-1]["score_min"]
                == 0
            )

            print("PASS: V2 JSONB report persisted")
            print("PASS: Nullable scores preserved")
            print("PASS: Assessment order preserved")
            print("PASS: Coverage and range consistent")
            print("PASS: Unanswered response handled")

            print(json.dumps(
                details,
                indent=2,
                default=str,
            ))

            owner = db.get(User, owner_id)

            retrieved = get_report(
                interview_id, owner, db
            )

            assert (
                retrieved.model_dump(mode="json")
                == original_report
            )

            session = get_session(
                interview_id, owner, db
            )

            assert session.status == "completed"
            assert len(session.messages) == 10

            assert (
                session.report.model_dump(mode="json")
                == original_report
            )

            print("PASS: Report retrieval consistent")
            print("PASS: Session restoration consistent")

            created_at = saved.created_at

        print("\n===== COMPLETION IDEMPOTENCY =====")

        with SessionLocal() as db:
            owner = db.get(User, owner_id)

            repeated = await complete_interview(
                interview_id, owner, db
            )

            assert (
                repeated.report.model_dump(mode="json")
                == original_report
            )

            saved = db.get(
                AssessmentReport, interview_id
            )

            assert saved.created_at == created_at

            print("PASS: Repeated completion preserved report")

        print("\n===== ACCOUNT OWNERSHIP =====")

        if other_id is None:
            print(
                "SKIPPED: A second registered "
                "account is required"
            )
        else:
            with SessionLocal() as db:
                other = db.get(User, other_id)

                for function in (
                    get_report,
                    get_session,
                ):
                    try:
                        function(
                            interview_id,
                            other,
                            db,
                        )
                    except HTTPException as exc:
                        assert exc.status_code in (
                            403, 404
                        )
                        print(
                            "PASS:",
                            function.__name__,
                            "denied cross-account access"
                        )
                    else:
                        raise AssertionError(
                            "Cross-account access allowed"
                        )

        print("\n===== CLASSIFICATION DIAGNOSTICS =====")

        expected = [
            "correct",
            "correct",
            "incorrect",
            "partial",
            "unanswered",
        ]

        matches = 0

        for index, item in enumerate(
            details["answers"]
        ):
            actual = item["quality"]
            target = expected[index]

            matches += int(actual == target)

            print(
                f"Q{index + 1}: "
                f"expected={target}, "
                f"actual={actual}"
            )

        print(
            "Diagnostic classification matches:",
            f"{matches}/5"
        )

        print("PERSISTENCE TEST PASSED")

    finally:
        if fixture_created:
            with SessionLocal() as db:
                fixture = db.get(
                    Interview, interview_id
                )

                if fixture is not None:
                    assert fixture.role == (
                        "TEST: Assessment Persistence"
                    )

                    db.delete(fixture)
                    db.commit()

            with SessionLocal() as db:
                assert db.get(
                    Interview, interview_id
                ) is None

                assert db.get(
                    AssessmentReport, interview_id
                ) is None

            print("PASS: Test fixture cleaned up")


if __name__ == "__main__":
    asyncio.run(main())
