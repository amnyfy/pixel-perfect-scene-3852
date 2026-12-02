import json
import os
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from training.job_manager import JobManager

from training.orchestrator import (
    prepare_job,
    execute_training,
)


class OrchestrationTests(unittest.TestCase):

    def setUp(self):

        self.directory = tempfile.TemporaryDirectory()

        self.addCleanup(self.directory.cleanup)

        self.root = Path(self.directory.name)

        self.manager = JobManager(
            self.root / "jobs"
        )

        self.config = self.root / "config.json"
        self.train = self.root / "train.jsonl"
        self.validation = self.root / "validation.jsonl"

        self.config.write_text(json.dumps({
            "task": "question_generation",
            "base_model": "Qwen/Qwen2.5-1.5B-Instruct",
            "minimum_training_examples": 100,
            "minimum_validation_examples": 20,
        }))

        self.write_examples(
            self.train, "train", 100
        )

        self.write_examples(
            self.validation, "validation", 20
        )

    def write_examples(self, path, prefix, count):

        with path.open("w") as handle:

            for index in range(count):

                row = {
                    "task": "question_generation",
                    "instruction": (
                        f"Synthetic test instruction "
                        f"{prefix} {index}."
                    ),
                    "output": (
                        f"Explain synthetic test concept "
                        f"{prefix} {index}?"
                    ),
                    "category": "Technical",
                    "difficulty": "Intermediate",
                    "source": "curated_reference",
                    "review_status": "verified",
                    "group_id": f"{prefix}-{index}",
                }

                handle.write(
                    json.dumps(row) + "\n"
                )

    def create(self):

        return self.manager.create(
            self.config,
            self.train,
            self.validation,
        )["id"]

    def ready(self):

        job_id = self.create()

        prepare_job(self.manager, job_id)

        return job_id

    def test_job_creation(self):

        job_id = self.create()

        self.assertEqual(
            self.manager.get(job_id)["status"],
            "queued",
        )

    def test_unique_job_ids(self):

        self.assertNotEqual(
            self.create(),
            self.create(),
        )

    def test_job_persistence(self):

        job_id = self.create()

        restored = JobManager(
            self.root / "jobs"
        )

        self.assertEqual(
            restored.get(job_id)["id"],
            job_id,
        )

    def test_invalid_job_id(self):

        with self.assertRaises(ValueError):
            self.manager.get("../invalid")

    def test_missing_input(self):

        self.train.unlink()

        with self.assertRaises(FileNotFoundError):
            self.create()

    def test_identical_inputs(self):

        self.validation.write_bytes(
            self.train.read_bytes()
        )

        with self.assertRaises(ValueError):
            self.create()

    def test_valid_input_integrity(self):

        self.assertTrue(
            self.manager.verify_inputs(
                self.create()
            )
        )

    def test_modified_input_rejected(self):

        job_id = self.create()

        self.train.write_text("modified")

        with self.assertRaises(ValueError):
            self.manager.verify_inputs(job_id)

    def test_deleted_input_rejected(self):

        job_id = self.create()

        self.train.unlink()

        with self.assertRaises(ValueError):
            self.manager.verify_inputs(job_id)

    def test_invalid_transition(self):

        with self.assertRaises(ValueError):

            self.manager.transition(
                self.create(),
                "trained",
            )

    def test_cancel_queued_job(self):

        job_id = self.create()

        self.manager.transition(
            job_id, "cancelled"
        )

        self.assertEqual(
            self.manager.get(job_id)["status"],
            "cancelled",
        )

    def test_prepare_valid_job(self):

        job_id = self.ready()

        self.assertEqual(
            self.manager.get(job_id)["status"],
            "ready",
        )

    def test_insufficient_training_data(self):

        self.write_examples(
            self.train, "train", 99
        )

        job_id = self.create()

        with self.assertRaises(ValueError):
            prepare_job(self.manager, job_id)

        self.assertEqual(
            self.manager.get(job_id)["status"],
            "failed",
        )

    def test_insufficient_validation_data(self):

        self.write_examples(
            self.validation, "validation", 19
        )

        with self.assertRaises(ValueError):
            self.ready()

    def test_group_leakage_rejected(self):

        self.write_examples(
            self.validation, "train", 20
        )

        with self.assertRaises(ValueError):
            self.ready()

    def test_modified_job_fails_preparation(self):

        job_id = self.create()

        self.train.write_text("modified")

        with self.assertRaises(ValueError):
            prepare_job(self.manager, job_id)

        self.assertEqual(
            self.manager.get(job_id)["status"],
            "failed",
        )

    def test_execution_lock(self):

        with self.manager.execution_lock():

            with self.assertRaises(RuntimeError):

                with self.manager.execution_lock():
                    pass

    def test_lock_released_after_failure(self):

        with self.assertRaises(ValueError):

            with self.manager.execution_lock():
                raise ValueError("Synthetic failure")

        with self.manager.execution_lock():
            pass

    def test_training_confirmation_required(self):

        with self.assertRaises(RuntimeError):

            execute_training(
                self.manager,
                self.ready(),
                "a" * 40,
            )

    def test_training_disabled(self):

        job_id = self.ready()

        with patch.dict(os.environ, {}, clear=True):

            with self.assertRaisesRegex(
                RuntimeError,
                "Training is disabled",
            ):

                execute_training(
                    self.manager,
                    job_id,
                    "a" * 40,
                    confirmed=True,
                )

    def test_gpu_approval_required(self):

        job_id = self.ready()

        with patch.dict(
            os.environ,
            {"INTERVIEWAI_ENABLE_TRAINING": "1"},
            clear=True,
        ):

            with self.assertRaisesRegex(
                RuntimeError,
                "GPU training environment not approved",
            ):

                execute_training(
                    self.manager,
                    job_id,
                    "a" * 40,
                    confirmed=True,
                )

    def test_recover_interrupted_job(self):

        job_id = self.ready()

        self.manager.transition(
            job_id, "running"
        )

        recovered = (
            self.manager.recover_interrupted()
        )

        self.assertEqual(recovered, [job_id])

        self.assertEqual(
            self.manager.get(job_id)["status"],
            "interrupted",
        )

    def test_recovery_preserves_ready_jobs(self):

        job_id = self.ready()

        self.assertEqual(
            self.manager.recover_interrupted(),
            [],
        )

        self.assertEqual(
            self.manager.get(job_id)["status"],
            "ready",
        )

    def test_recovery_blocked_during_execution(self):

        with self.manager.execution_lock():

            with self.assertRaises(RuntimeError):

                self.manager.recover_interrupted()

    def test_no_automatic_deployment(self):

        job = self.manager.get(self.ready())

        self.assertFalse(
            job["deployment_approved"]
        )

    def test_job_history(self):

        job = self.manager.get(self.ready())

        self.assertEqual(
            [
                event["status"]
                for event in job["history"]
            ],
            ["queued", "validating", "ready"],
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
