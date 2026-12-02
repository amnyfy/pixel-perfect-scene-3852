import json

from pathlib import Path

from training.dataset_validation import (
    load_dataset,
    validate_split,
)


def check_eligibility(config_path, train_path, validation_path):

    config = json.loads(
        Path(config_path).read_text()
    )

    if config.get("task") != "question_generation":
        raise ValueError("Unsupported training task.")

    if (
        config.get("base_model")
        != "Qwen/Qwen2.5-1.5B-Instruct"
    ):
        raise ValueError("Unexpected base model.")

    minimum_train = config.get(
        "minimum_training_examples"
    )

    minimum_validation = config.get(
        "minimum_validation_examples"
    )

    if (
        type(minimum_train) is not int
        or minimum_train < 100
    ):
        raise ValueError(
            "Invalid minimum training size."
        )

    if (
        type(minimum_validation) is not int
        or minimum_validation < 20
    ):
        raise ValueError(
            "Invalid minimum validation size."
        )

    train = load_dataset(train_path)

    validation = load_dataset(validation_path)

    validate_split(train, validation)

    if len(train) < minimum_train:
        raise ValueError(
            "Insufficient training examples."
        )

    if len(validation) < minimum_validation:
        raise ValueError(
            "Insufficient validation examples."
        )

    return {
        "structurally_eligible": True,
        "training_examples": len(train),
        "validation_examples": len(validation),
        "independent_review_required": True,
        "deployment_approved": False,
    }
