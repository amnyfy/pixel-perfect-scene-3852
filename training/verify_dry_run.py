import json
import subprocess
import sys
import tempfile

from pathlib import Path


def main():

    with tempfile.TemporaryDirectory() as directory:

        root = Path(directory)

        train = root / "train.jsonl"
        validation = root / "validation.jsonl"

        def write_examples(path, prefix, count):

            with path.open("w") as handle:

                for index in range(count):

                    row = {
                        "task": "question_generation",
                        "instruction": (
                            "Synthetic pipeline fixture "
                            f"{prefix} {index}."
                        ),
                        "output": (
                            "Explain synthetic test concept "
                            f"{prefix} {index}?"
                        ),
                        "category": "Technical",
                        "difficulty": "Intermediate",
                        "source": "curated_reference",
                        "review_status": "verified",
                        "group_id": f"{prefix}-{index}",
                    }

                    handle.write(json.dumps(row) + "\n")

        write_examples(train, "train", 100)
        write_examples(validation, "validation", 20)

        output = root / "model-output"

        command = [
            sys.executable,
            "-m",
            "training.train_lora",
            "--config",
            "training/configs/question_generation.json",
            "--train",
            str(train),
            "--validation",
            str(validation),
            "--output",
            str(output),
        ]

        subprocess.run(
            command + ["--dry-run"],
            check=True,
        )

        assert not output.exists()

        import os

        env = dict(os.environ)
        env.pop("INTERVIEWAI_ENABLE_TRAINING", None)

        result = subprocess.run(
            command,
            env=env,
            capture_output=True,
            text=True,
        )

        assert result.returncode != 0
        assert "Training is disabled." in result.stderr
        assert not output.exists()

        print("PASS: Training disabled by default.")
        print("PASS: No model output created.")
        print("PASS: Synthetic dry-run fixtures cleaned up.")
        print("No actual training performed.")


if __name__ == "__main__":
    main()
