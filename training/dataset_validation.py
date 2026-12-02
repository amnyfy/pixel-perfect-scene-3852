import hashlib
import json
from pathlib import Path


ALLOWED_TASK = "question_generation"

ALLOWED_CATEGORIES = {
    "Technical",
    "HR",
    "Behavioral",
}

ALLOWED_DIFFICULTIES = {
    "Beginner",
    "Intermediate",
    "Advanced",
}

REQUIRED_FIELDS = {
    "task",
    "instruction",
    "output",
    "category",
    "difficulty",
    "source",
    "review_status",
    "group_id",
}

MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_ROWS = 10000


def canonical(value):
    return " ".join(value.casefold().split())


def digest(value):
    return hashlib.sha256(
        canonical(value).encode("utf-8")
    ).hexdigest()


def validate_row(row):

    if not isinstance(row, dict):
        raise ValueError("Invalid dataset row.")

    if set(row) != REQUIRED_FIELDS:
        raise ValueError("Unexpected dataset fields.")

    if not all(
        isinstance(value, str)
        for value in row.values()
    ):
        raise ValueError("Invalid field type.")

    if row["task"] != ALLOWED_TASK:
        raise ValueError("Unsupported training task.")

    if row["source"] != "curated_reference":
        raise ValueError("Unapproved dataset source.")

    if row["review_status"] != "verified":
        raise ValueError("Unverified reference.")

    if row["category"] not in ALLOWED_CATEGORIES:
        raise ValueError("Invalid category.")

    if row["difficulty"] not in ALLOWED_DIFFICULTIES:
        raise ValueError("Invalid difficulty.")

    if not 20 <= len(row["instruction"]) <= 3000:
        raise ValueError("Invalid instruction length.")

    if not 15 <= len(row["output"]) <= 400:
        raise ValueError("Invalid output length.")

    if not row["output"].strip().endswith("?"):
        raise ValueError("Output must be a question.")

    if not 1 <= len(row["group_id"]) <= 100:
        raise ValueError("Invalid group identifier.")

    for field in ("instruction", "output"):
        value = row[field]

        if any(
            ord(char) < 32
            and char not in "\n\r\t"
            for char in value
        ):
            raise ValueError("Invalid control character.")

    return row


def load_dataset(path):

    path = Path(path)

    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError("Dataset file too large.")

    rows = []
    seen = set()

    with path.open(encoding="utf-8") as handle:

        for line in handle:

            if not line.strip():
                continue

            row = validate_row(json.loads(line))

            key = digest(row["output"])

            if key in seen:
                raise ValueError("Duplicate question.")

            seen.add(key)
            rows.append(row)

            if len(rows) > MAX_ROWS:
                raise ValueError("Dataset row limit exceeded.")

    if not rows:
        raise ValueError("Empty dataset.")

    return rows


def validate_split(train, validation):

    train_groups = {
        row["group_id"] for row in train
    }

    validation_groups = {
        row["group_id"] for row in validation
    }

    if train_groups & validation_groups:
        raise ValueError("Group leakage between splits.")

    train_outputs = {
        digest(row["output"]) for row in train
    }

    validation_outputs = {
        digest(row["output"]) for row in validation
    }

    if train_outputs & validation_outputs:
        raise ValueError("Question leakage between splits.")

    return True
