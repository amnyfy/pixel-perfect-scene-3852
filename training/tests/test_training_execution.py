import json
import os
import subprocess
import unittest

from pathlib import Path
from unittest.mock import patch

from training.tests import test_orchestration

from training.orchestrator import execute_training


class TrainingExecutionTests(unittest.TestCase):

    def setUp(self):

        self.fixture = (
            test_orchestration.OrchestrationTests()
        )

        self.fixture.setUp()

        self.addCleanup(
            self.fixture.doCleanups
        )

        self.manager = self.fixture.manager

        self.job_id = self.fixture.ready()

        environment = patch.dict(
            os.environ,
            {
                "INTERVIEWAI_ENABLE_TRAINING": "1",
                "INTERVIEWAI_GPU_APPROVED": "1",
            },
            clear=True,
        )

        environment.start()

        self.addCleanup(environment.stop)

    def run_job(self):

        return execute_training(
            self.manager,
            self.job_id,
            "a" * 40,
            confirmed=True,
        )

    def simulated_success(self, command, **kwargs):

        output = Path(
            command[command.index("--output") + 1]
        )

        adapter = output / "adapter"

        adapter.mkdir(parents=True)

        (output / "manifest.json").write_text(
            json.dumps({"synthetic": True})
        )

        (
            adapter / "adapter_model.safetensors"
        ).write_bytes(b"synthetic fixture")

    def test_simulated_success(self):

        with patch(
            "training.orchestrator.subprocess.run",
            side_effect=self.simulated_success,
        ):

            result = self.run_job()

        self.assertEqual(
            result["status"],
            "trained",
        )

        self.assertFalse(
            result["deployment_approved"]
        )

    def test_subprocess_failure(self):

        with patch(
            "training.orchestrator.subprocess.run",
            side_effect=subprocess.CalledProcessError(
                1, ["synthetic"]
            ),
        ):

            with self.assertRaises(
                subprocess.CalledProcessError
            ):
                self.run_job()

        self.assertEqual(
            self.manager.get(self.job_id)["status"],
            "failed",
        )

    def test_training_timeout(self):

        with patch(
            "training.orchestrator.subprocess.run",
            side_effect=subprocess.TimeoutExpired(
                ["synthetic"], 1
            ),
        ):

            with self.assertRaises(
                subprocess.TimeoutExpired
            ):
                self.run_job()

        self.assertEqual(
            self.manager.get(self.job_id)["status"],
            "failed",
        )

    def test_missing_artifacts(self):

        with patch(
            "training.orchestrator.subprocess.run"
        ):

            with self.assertRaises(RuntimeError):
                self.run_job()

        self.assertEqual(
            self.manager.get(self.job_id)["status"],
            "failed",
        )

    def test_keyboard_interrupt(self):

        with patch(
            "training.orchestrator.subprocess.run",
            side_effect=KeyboardInterrupt,
        ):

            with self.assertRaises(KeyboardInterrupt):
                self.run_job()

        self.assertEqual(
            self.manager.get(self.job_id)["status"],
            "interrupted",
        )

    def test_modified_input_prevents_execution(self):

        self.fixture.train.write_text("modified")

        with patch(
            "training.orchestrator.subprocess.run"
        ) as mocked:

            with self.assertRaises(ValueError):
                self.run_job()

            mocked.assert_not_called()

        self.assertEqual(
            self.manager.get(self.job_id)["status"],
            "failed",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
