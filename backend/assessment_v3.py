import httpx

from assessment_guard import screen_answer
from adaptive_policy import is_unknown_answer

from assessment_v2 import (
    make_assessment,
    summarize_assessments,
)

from assessment_dimensions import (
    classify_dimensions,
)


async def assess_answer(
    client,
    question,
    answer,
    category="Technical",
):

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

        result = await classify_dimensions(
            client,
            question,
            answer,
            category,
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
            question, "uncertain"
        )
