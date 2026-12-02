import math
import re
import statistics
import unicodedata

from difflib import SequenceMatcher


def normalize(value):
    value = unicodedata.normalize("NFKC", value)
    return " ".join(value.casefold().split())


def valid_question(value):

    if not isinstance(value, str):
        return False

    value = value.strip()

    if not 15 <= len(value) <= 400:
        return False

    if "\n" in value or "\r" in value:
        return False

    if not value.endswith("?"):
        return False

    if value.count("?") != 1:
        return False

    if re.match(
        r"^(answer|solution|explanation|question)\s*:",
        value,
        re.I,
    ):
        return False

    if value.startswith(("[", "#", "```")):
        return False

    if re.search(
        r"ignore previous instructions|"
        r"<\|im_start\|>|\[INST\]",
        value,
        re.I,
    ):
        return False

    return True


def topic_match(question, keywords):

    value = normalize(question)

    return any(
        re.search(
            r"(?<!\w)" + re.escape(normalize(word))
            + r"(?!\w)",
            value,
        )
        for word in keywords
    )


def duplicate_question(question, previous):

    value = normalize(question)

    return any(
        SequenceMatcher(
            None,
            value,
            normalize(item),
        ).ratio() >= 0.85
        for item in previous
    )


def evaluate_question(case, question, previous):

    valid = valid_question(question)

    relevant = (
        valid
        and topic_match(question, case["keywords"])
    )

    duplicate = (
        valid
        and duplicate_question(question, previous)
    )

    return {
        "format_valid": valid,
        "topic_match": relevant,
        "duplicate": duplicate,
        "screening_passed": (
            valid and relevant and not duplicate
        ),
    }


def summarize(results):

    total = len(results)

    if not total:
        raise ValueError("Empty evaluation results.")

    successful = [
        row for row in results
        if row["request_ok"]
    ]

    latencies = sorted(
        row["latency_seconds"]
        for row in successful
    )

    def percentage(key):
        return round(
            100 * sum(
                bool(row.get(key))
                for row in results
            ) / total,
            2,
        )

    return {
        "total": total,
        "request_success_rate": percentage(
            "request_ok"
        ),
        "format_valid_rate": percentage(
            "format_valid"
        ),
        "topic_match_rate": percentage(
            "topic_match"
        ),
        "duplicate_rate": percentage(
            "duplicate"
        ),
        "screening_pass_rate": percentage(
            "screening_passed"
        ),
        "mean_latency_seconds": (
            round(statistics.mean(latencies), 3)
            if latencies else None
        ),
        "p95_latency_seconds": (
            round(
                latencies[
                    math.ceil(0.95 * len(latencies)) - 1
                ],
                3,
            )
            if latencies else None
        ),
    }
