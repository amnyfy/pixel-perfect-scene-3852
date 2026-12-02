import re
import unicodedata

from ai_instruction_guard import (
    contains_instruction_override,
)


PATTERNS = {
    "email": re.compile(
        r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
        re.I,
    ),

    "phone_or_numeric_identifier": re.compile(
        r"(?<!\w)\+?\d(?:[\s().-]*\d){9,14}(?!\w)"
    ),

    "credential": re.compile(
        r"\b(?:password|passwd|api[_ -]?key|"
        r"access[_ -]?token|client[_ -]?secret)"
        r"\s*[:=]",
        re.I,
    ),

    "private_key": re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
        re.I,
    ),

    "jwt": re.compile(
        r"\beyJ[A-Za-z0-9_-]+\."
        r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b"
    ),

    "url": re.compile(
        r"https?://|www\.",
        re.I,
    ),

    "personal_identity": re.compile(
        r"\b(?:my name is|my address is|"
        r"my phone number|my email|"
        r"my passport|my aadhaar|"
        r"my social security number)\b",
        re.I,
    ),

    "local_path": re.compile(
        r"(?:/Users/|/home/|[A-Z]:\\Users\\)",
        re.I,
    ),
}


def normalize_text(value):
    value = unicodedata.normalize("NFKC", value)

    return "".join(
        char for char in value
        if unicodedata.category(char) != "Cf"
    ).strip()


def privacy_reasons(value):
    if not isinstance(value, str):
        return ["invalid_text"]

    value = normalize_text(value)

    reasons = []

    if not value:
        reasons.append("empty_text")

    if contains_instruction_override(value):
        reasons.append("instruction_override")

    for name, pattern in PATTERNS.items():
        if pattern.search(value):
            reasons.append(name)

    return reasons


def screen_example(question, answer):
    if not isinstance(question, str):
        return False, ["invalid_question"]

    if not isinstance(answer, str):
        return False, ["invalid_answer"]

    question = normalize_text(question)
    answer = normalize_text(answer)

    reasons = []

    if not 15 <= len(question) <= 2000:
        reasons.append("question_length")

    if not 1 <= len(answer) <= 4000:
        reasons.append("answer_length")

    reasons.extend(
        f"question_{reason}"
        for reason in privacy_reasons(question)
    )

    reasons.extend(
        f"answer_{reason}"
        for reason in privacy_reasons(answer)
    )

    return not reasons, sorted(set(reasons))
