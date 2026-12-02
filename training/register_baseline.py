import json

from pathlib import Path

from training.benchmark_model import (
    get_model_digest,
)

from training.model_registry import (
    ModelRegistry,
)


def main():

    model_name = "qwen2.5:1.5b"
    version = "question-baseline-v1"

    digest = get_model_digest(model_name)

    registry = ModelRegistry(
        Path("training/registry/question_models.json")
    )

    state = registry.snapshot()

    if version in state["models"]:

        existing = state["models"][version]

        if existing["digest"] != digest:
            raise RuntimeError(
                "Installed baseline digest has changed."
            )

        if existing["model_name"] != model_name:
            raise RuntimeError(
                "Registered model name has changed."
            )

        print("Baseline already registered.")

    else:

        registry.register(
            version=version,
            model_name=model_name,
            digest=digest,
            baseline=True,
        )

        print("Baseline registered.")

    print(json.dumps(
        registry.snapshot(),
        indent=2,
    ))

    print("Live Ollama configuration unchanged.")


if __name__ == "__main__":
    main()
