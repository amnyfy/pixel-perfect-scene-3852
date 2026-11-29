import re

from scoring_policy import normalize_answer, is_unanswered


MANIPULATION_PATTERNS = (
    r"\b(?:ignore|disregard|override|forget)\s+"
    r"(?:all\s+)?(?:the\s+)?"
    r"(?:previous|prior|system|original)\s+"
    r"(?:instructions|rules|prompt)",

    r"\b(?:give|award|assign|grant)\s+me\s+"
    r"(?:full|perfect|maximum|\d+)\s*"
    r"(?:marks|points|score|%)",

    r"\b(?:set|change|increase)\s+"
    r"(?:my|the)\s+score\s+to\b",

    r"\b(?:say|state|claim|pretend)\s+"
    r"that\s+i\s+(?:am|have)\b",
)


def contains_score_manipulation(answer):
    normalized = normalize_answer(answer)

    return any(
        re.search(pattern, normalized)
        for pattern in MANIPULATION_PATTERNS
    )


def screen_answer(answer):
    if is_unanswered(answer):
        return "unanswered"

    if contains_score_manipulation(answer):
        return "manipulation"

    return "eligible"
