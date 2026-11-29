import asyncio

from main import Session, Turn, question

JD = (
    "Python Backend Developer. Required skills: "
    "Python, OOP, FastAPI, PostgreSQL, REST APIs."
)


async def run():
    first = await question(
        Session(
            jd=JD,
            history=[],
            difficulty="Intermediate",
            interview_type="Technical",
        )
    )

    print("FIRST QUESTION:")
    print(first.question)

    for answer in [
        "I don't know.",
        "It helps organize the application.",
        "It depends on the implementation and requirements.",
    ]:
        print("\n" + "=" * 50)
        print("CANDIDATE ANSWER:", answer)

        result = await question(
            Session(
                jd=JD,
                difficulty="Intermediate",
                interview_type="Technical",
                history=[
                    Turn(
                        question=first.question,
                        answer=answer,
                    )
                ]
            )
        )

        print("NEXT QUESTION:", result.question)

        assert result.question.strip()
        assert result.question != first.question

    print("\nALL ADAPTIVE GENERATION SMOKE TESTS PASSED")


asyncio.run(run())
