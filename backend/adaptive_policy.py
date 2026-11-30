import re
from typing import Literal

from pydantic import BaseModel, Field


class AnswerSignal(BaseModel):
    quality: Literal[
        "unknown",
        "weak",
        "partial",
        "strong",
    ]

    knowledge_gap: str = Field(
        default="",
        max_length=180
    )


NO_ANSWER = {
    "",
    "idk",
    "i don't know",
    "i do not know",
    "no idea",
    "skip",
    "not sure",
    "i have not studied it",
}


def is_unknown_answer(answer):
    import unicodedata
    from scoring_policy import is_unanswered

    normalized = unicodedata.normalize(
        "NFKC", answer
    ).casefold()

    normalized = normalized.replace("’", "'")
    normalized = normalized.replace("‘", "'")

    normalized = " ".join(
        normalized.strip().split()
    ).rstrip(".!?")

    explicit_unknown = {
        "",
        "i don't know",
        "i do not know",
        "don't know",
        "not sure",
        "i am not sure",
        "i'm not sure",
        "skip",
        "skip this question",
        "next question",
        "no answer",
        "pass",
        "idk",
    }

    return (
        normalized in explicit_unknown
        or is_unanswered(answer)
        or normalized in NO_ANSWER
    )


def effective_difficulty(baseline, quality):
    levels = [
        "Beginner",
        "Intermediate",
        "Advanced",
    ]

    index = levels.index(baseline)

    if quality in {"unknown", "weak"}:
        index = max(0, index - 1)

    elif quality == "strong":
        index = min(2, index + 1)

        if baseline == "Beginner":
            index = 0

    return levels[index]


def get_saved_topic(question):
    match = re.match(
        r"^\[([^\]]+)\]", question
    )

    return match.group(1) if match else None


def can_follow_up(history, category, previous_category, quality):
    if not history:
        return False

    if category != "Technical":
        return False

    if previous_category != "Technical":
        return False

    if quality != "partial":
        return False

    # Reserve the final question for skill coverage.
    if len(history) >= 4:
        return False

    topics = [
        get_saved_topic(turn.question)
        for turn in history
    ]

    topics = [
        topic.casefold()
        for topic in topics
        if topic
    ]

    # Conservative limit on repeated topics.
    if len(topics) != len(set(topics)):
        return False

    return bool(get_saved_topic(history[-1].question))
