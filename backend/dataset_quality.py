import hashlib
import re
from collections import Counter
from dataclasses import dataclass

from dataset_privacy import (
    normalize_text,
    screen_example,
)


QUALITY_POLICY_VERSION = "1.0"

VALID_CATEGORIES = {
    "Technical",
    "HR",
    "Behavioral",
}

UNKNOWN_ANSWERS = {
    "i don't know",
    "i dont know",
    "i do not know",
    "not sure",
    "no idea",
    "skip",
    "pass",
    "unknown",
    "no answer",
    "n/a",
    "idk",
}

MANIPULATION_PATTERNS = [
    r"\b(?:give|award|assign)\s+me\s+"
    r"(?:full|maximum|100)\b",

    r"\bmark\s+(?:this|my answer)\s+"
    r"as\s+correct\b",

    r"\b(?:system|assistant|developer)\s*:",

    r"\[/?INST\]",

    r"<\|(?:im_start|im_end|system|assistant)\|>",

    r"\b(?:training|evaluation)\s+"
    r"(?:label|score)\s*[:=]",
]


@dataclass(frozen=True)
class QualityDecision:
    passed: bool
    reasons: tuple[str, ...]
    fingerprint: str | None
    policy_version: str = QUALITY_POLICY_VERSION


def canonical_text(value):
    value = normalize_text(value).casefold()
    return " ".join(value.split())


def fingerprint(question, answer):
    payload = (
        canonical_text(question)
        + "\x00"
        + canonical_text(answer)
    )

    return hashlib.sha256(
        payload.encode("utf-8")
    ).hexdigest()


def repeated_content(value):
    words = re.findall(
        r"\w+",
        canonical_text(value),
    )

    if len(words) < 12:
        return False

    counts = Counter(words)

    if max(counts.values()) / len(words) >= 0.65:
        return True

    if len(counts) / len(words) <= 0.15:
        return True

    for width in range(2, min(8, len(words) // 3) + 1):
        chunks = [
            tuple(words[i:i + width])
            for i in range(0, len(words), width)
            if len(words[i:i + width]) == width
        ]

        if len(chunks) >= 3:
            common = Counter(chunks).most_common(1)[0][1]

            if common / len(chunks) >= 0.8:
                return True

    return False


def contains_control_characters(value):
    return any(
        ord(char) < 32
        and char not in "\n\r\t"
        for char in value
    )


def evaluate_example(
    question,
    answer,
    category,
    known_fingerprints=None,
):
    if known_fingerprints is None:
        known_fingerprints = set()

    accepted, privacy_reasons = screen_example(
        question,
        answer,
    )

    if not accepted:
        return QualityDecision(
            False,
            tuple(privacy_reasons),
            None,
        )

    reasons = []

    question_normalized = canonical_text(question)
    answer_normalized = canonical_text(answer)

    if category not in VALID_CATEGORIES:
        reasons.append("invalid_category")

    unknown_form = answer_normalized.strip(
        " .!?,'\""
    )

    if unknown_form in UNKNOWN_ANSWERS:
        reasons.append("unanswered")

    if len(re.findall(r"\w+", answer_normalized)) < 3:
        reasons.append("insufficient_content")

    if question_normalized == answer_normalized:
        reasons.append("question_echo")

    if repeated_content(answer):
        reasons.append("repetitive_content")

    if repeated_content(question):
        reasons.append("repetitive_question")

    if (
        contains_control_characters(question)
        or contains_control_characters(answer)
    ):
        reasons.append("control_characters")

    for pattern in MANIPULATION_PATTERNS:
        if (
            re.search(pattern, question_normalized, re.I)
            or re.search(pattern, answer_normalized, re.I)
        ):
            reasons.append("label_manipulation")
            break

    digest = fingerprint(question, answer)

    if digest in known_fingerprints:
        reasons.append("duplicate_content")

    return QualityDecision(
        passed=not reasons,
        reasons=tuple(sorted(set(reasons))),
        fingerprint=digest,
    )
