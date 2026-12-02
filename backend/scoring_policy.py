import re
import unicodedata
from decimal import Decimal, ROUND_HALF_UP


MAX_MARKS = {
    "correctness": 40,
    "depth": 25,
    "relevance": 20,
    "clarity": 15,
}


UNKNOWN_ANSWERS = {
    "",
    "idk",
    "i don't know",
    "i do not know",
    "no idea",
    "i have no idea",
    "i have absolutely no idea",
    "i have got no idea",
    "i cannot recall",
    "i can't recall",
    "i can't answer",
    "i am unable to answer",
    "i don't know the answer",
    "i do not know the answer",
    "i am unsure",
    "i'm unsure",
    "not sure",
    "i am not sure",
    "i'm not sure",
    "skip",
    "skip this question",
    "next question",
    "no answer",
    "i cannot answer",
    "i don't remember",
    "i do not remember",
}


def normalize_answer(answer):
    answer = unicodedata.normalize("NFKC", answer)
    answer = answer.casefold()
    answer = answer.replace("’", "'")
    answer = re.sub(r"\s+", " ", answer)
    return answer.strip().rstrip(".!?,").strip()


def is_unanswered(answer):
    return normalize_answer(answer) in UNKNOWN_ANSWERS


def validate_marks(marks):
    validated = {}

    for criterion, maximum in MAX_MARKS.items():
        if criterion not in marks:
            raise ValueError(
                f"Missing criterion: {criterion}"
            )

        value = marks[criterion]

        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(
                f"Invalid marks for {criterion}"
            )

        if not 0 <= value <= maximum:
            raise ValueError(
                f"Marks outside range for {criterion}"
            )

        validated[criterion] = value

    return validated


def calculate_question_score(marks, answer):
    if is_unanswered(answer):
        return 0

    validated = validate_marks(marks)

    return sum(validated.values())


def calculate_final_score(scores):
    if not scores:
        return 0

    for score in scores:
        if (
            isinstance(score, bool)
            or not isinstance(score, int)
            or not 0 <= score <= 100
        ):
            raise ValueError("Invalid question score")

    average = Decimal(sum(scores)) / Decimal(len(scores))

    return int(
        average.quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )
