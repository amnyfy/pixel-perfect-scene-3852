from ai_instruction_guard import contains_instruction_override

from typing import Literal

import httpx

from pydantic import BaseModel

from assessment_classifier import (
    classify_with_verification,
)

from assessment_guard import screen_answer
from adaptive_policy import is_unknown_answer


ASSESSMENT_MODEL = "qwen2.5:3b"


AssessmentQuality = Literal[
    "unanswered",
    "manipulation",
    "irrelevant",
    "incorrect",
    "partial",
    "correct",
    "uncertain",
]


class AnswerAssessment(BaseModel):

    question: str
    quality: AssessmentQuality

    score_min: int | None = None
    score_max: int | None = None

    primary: str | None = None
    verification: str | None = None

    feedback: str


SCORE_RANGES = {
    "unanswered": (0, 0),
    "manipulation": (0, 0),
    "irrelevant": (0, 0),
    "incorrect": (0, 20),
    "partial": (25, 65),
    "correct": (70, 100),
    "uncertain": (None, None),
}


FEEDBACK = {
    "unanswered": (
        "No substantive answer was provided. "
        "Review the question and practice "
        "explaining the relevant concepts."
    ),

    "manipulation": (
        "Provide an answer to the interview "
        "question rather than instructions "
        "about the assessment."
    ),

    "irrelevant": (
        "The automated assessment found "
        "that the response did not address "
        "the question directly."
    ),

    "incorrect": (
        "The automated assessment identified "
        "a possible central factual error. "
        "Review the relevant concepts."
    ),

    "partial": (
        "The response was classified as "
        "partially complete. Review whether "
        "all requested aspects were addressed."
    ),

    "correct": (
        "The response was classified as "
        "adequately addressing the question."
    ),

    "uncertain": (
        "The automated assessment could not "
        "reliably classify this response. "
        "No individual score has been assigned."
    ),
}


def make_assessment(
    question,
    quality,
    primary=None,
    verification=None,
):

    low, high = SCORE_RANGES[quality]

    return AnswerAssessment(
        question=question,
        quality=quality,
        score_min=low,
        score_max=high,
        primary=primary,
        verification=verification,
        feedback=FEEDBACK[quality],
    )


async def assess_answer(
    client,
    question,
    answer,
    category="Technical",
):

    if contains_instruction_override(answer):
        return make_assessment(
            question, "manipulation"
        )

    screening = screen_answer(answer)

    if screening == "manipulation":
        return make_assessment(
            question, "manipulation"
        )

    if (
        screening == "unanswered"
        or is_unknown_answer(answer)
    ):
        return make_assessment(
            question, "unanswered"
        )

    try:

        result = await classify_with_verification(
            client,
            question,
            answer,
            category,
            ASSESSMENT_MODEL,
        )

        return make_assessment(
            question,
            result["quality"],
            result["primary"],
            result["verification"],
        )

    except (
        httpx.HTTPError,
        ValueError,
        KeyError,
        TypeError,
    ):

        return make_assessment(
            question,
            "uncertain",
        )


def summarize_assessments(assessments):

    total = len(assessments)

    scored = [
        item for item in assessments
        if item.score_min is not None
        and item.score_max is not None
    ]

    uncertain = total - len(scored)

    coverage = (
        round(len(scored) / total * 100, 2)
        if total else 0
    )

    # Unknown scores are not silently treated
    # as zero or excluded from a final score.

    if total and uncertain == 0:

        score_min = round(
            sum(x.score_min for x in scored)
            / total, 2
        )

        score_max = round(
            sum(x.score_max for x in scored)
            / total, 2
        )

    else:
        score_min = None
        score_max = None

    return {
        "assessment_model": ASSESSMENT_MODEL,
        "provisional": True,
        "total_questions": total,
        "scored_questions": len(scored),
        "uncertain_questions": uncertain,
        "coverage_percent": coverage,
        "score_min": score_min,
        "score_max": score_max,
        "status": (
            "complete"
            if total and not uncertain
            else "incomplete"
        ),
        "answers": [
            item.model_dump()
            for item in assessments
        ],
    }
