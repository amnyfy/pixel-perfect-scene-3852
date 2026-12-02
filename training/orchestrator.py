import argparse
import json
import os
import subprocess
import sys

from pathlib import Path

from training.job_manager import JobManager

from training.training_eligibility import (
    check_eligibility,
)


def prepare_job(manager, job_id):

    with manager.execution_lock():

        manager.transition(
            job_id,
            "validating",
        )

        try:

            manager.verify_inputs(job_id)

            job = manager.get(job_id)

            inputs = job["inputs"]

            result = check_eligibility(
                inputs["config"]["path"],
                inputs["train"]["path"],
                inputs["validation"]["path"],
            )

            manager.verify_inputs(job_id)

        except Exception as exc:

            manager.transition(
                job_id,
                "failed",
                reason=type(exc).__name__,
            )

            raise

        manager.transition(
            job_id,
            "ready",
        )

        return result


def execute_training(
    manager,
    job_id,
    revision,
    confirmed=False,
):

    if confirmed is not True:
        raise RuntimeError(
            "Explicit training confirmation required."
        )

    if (
        os.environ.get("INTERVIEWAI_ENABLE_TRAINING")
        != "1"
    ):
        raise RuntimeError("Training is disabled.")

    if (
        os.environ.get("INTERVIEWAI_GPU_APPROVED")
        != "1"
    ):
        raise RuntimeError(
            "GPU training environment not approved."
        )

    with manager.execution_lock():

        job = manager.get(job_id)

        if job["status"] != "ready":
            raise ValueError("Job is not ready.")

        inputs = job["inputs"]

        try:

            manager.verify_inputs(job_id)

            check_eligibility(
                inputs["config"]["path"],
                inputs["train"]["path"],
                inputs["validation"]["path"],
            )

        except Exception as exc:

            manager.transition(
                job_id,
                "failed",
                reason=type(exc).__name__,
            )

            raise

        output = (
            manager.root
            / "artifacts"
            / job_id
        )

        if output.exists():
            raise RuntimeError(
                "Job output already exists."
            )

        manager.transition(job_id, "running")

        command = [
            sys.executable,
            "-m",
            "training.train_lora",
            "--config",
            inputs["config"]["path"],
            "--train",
            inputs["train"]["path"],
            "--validation",
            inputs["validation"]["path"],
            "--output",
            str(output),
            "--revision",
            revision,
        ]

        try:

            subprocess.run(
                command,
                check=True,
                timeout=86400,
            )

            manager.verify_inputs(job_id)

            if not (
                output / "manifest.json"
            ).is_file():
                raise RuntimeError(
                    "Training manifest missing."
                )

            if not (
                output / "adapter"
                / "adapter_model.safetensors"
            ).is_file():
                raise RuntimeError(
                    "Adapter weights missing."
                )

        except KeyboardInterrupt:

            manager.transition(
                job_id,
                "interrupted",
                reason="Operator interrupted training.",
            )

            raise

        except Exception as exc:

            manager.transition(
                job_id,
                "failed",
                reason=type(exc).__name__,
            )

            raise

        return manager.transition(
            job_id,
            "trained",
        )


def main():

    parser = argparse.ArgumentParser()

    commands = parser.add_subparsers(
        dest="command",
        required=True,
    )

    create = commands.add_parser("create")

    create.add_argument("--config", required=True)
    create.add_argument("--train", required=True)
    create.add_argument("--validation", required=True)

    for name in ("prepare", "status"):

        command = commands.add_parser(name)

        command.add_argument(
            "--job",
            required=True,
        )

    run = commands.add_parser("run")

    run.add_argument("--job", required=True)
    run.add_argument("--revision", required=True)

    run.add_argument(
        "--confirm-training",
        action="store_true",
    )

    commands.add_parser("recover")

    args = parser.parse_args()

    manager = JobManager(
        Path("training/jobs")
    )

    if args.command == "create":

        result = manager.create(
            args.config,
            args.train,
            args.validation,
        )

    elif args.command == "prepare":

        result = prepare_job(
            manager,
            args.job,
        )

    elif args.command == "status":

        result = manager.get(args.job)

    elif args.command == "recover":

        result = {
            "interrupted_jobs":
                manager.recover_interrupted()
        }

    else:

        result = execute_training(
            manager,
            args.job,
            args.revision,
            confirmed=args.confirm_training,
        )

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
