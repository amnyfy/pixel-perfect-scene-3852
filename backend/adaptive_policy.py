import re
from typing import Literal

from pydantic import BaseModel


class AnswerSignal(BaseModel):
    quality: Literal[
        "unknown",
        "weak",
        "partial",
        "strong",
    ]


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
    normalized = " ".join(
        answer.lower().strip().split()
    ).rstrip(".!?")

    return normalized in NO_ANSWER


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
