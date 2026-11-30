import httpx

from assessment_v2 import (
    assess_answer,
    summarize_assessments,
)

from interview_policy import get_question_category


async def build_persistent_assessment(
    history,
    interview_type,
):

    assessments = []

    async with httpx.AsyncClient(
        timeout=30
    ) as client:

        for index, turn in enumerate(history):

            category = get_question_category(
                interview_type,
                index,
            )

            assessment = await assess_answer(
                client,
                turn.question,
                turn.answer,
                category,
            )

            assessments.append(assessment)

    details = summarize_assessments(
        assessments
    )

    details["engine_version"] = "v2"

    strengths = []
    improvements = []

    for index, item in enumerate(
        assessments, 1
    ):

        feedback = (
            f"Q{index}: {item.feedback}"
        )

        if item.quality == "correct":
            strengths.append(feedback)

        else:
            improvements.append(feedback)

    return {
        "score": None,
        "strengths": strengths,
        "improvements": improvements,
        "assessment_details": details,
    }
