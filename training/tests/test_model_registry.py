import tempfile
import unittest

from pathlib import Path

from training.model_registry import (
    ModelRegistry,
)


class ModelRegistryTests(unittest.TestCase):

    def setUp(self):

        self.directory = tempfile.TemporaryDirectory()

        self.addCleanup(
            self.directory.cleanup
        )

        self.path = (
            Path(self.directory.name)
            / "registry.json"
        )

        self.registry = ModelRegistry(self.path)

        self.registry.register(
            "baseline-v1",
            "synthetic-baseline",
            "a" * 64,
            baseline=True,
        )

    def candidate(self):

        self.registry.register(
            "candidate-v2",
            "synthetic-candidate",
            "b" * 64,
        )

    def evaluate(self, passed=True):

        self.registry.record_evaluation(
            "candidate-v2",
            "baseline-v1",
            "c" * 64,
            passed,
        )

    def approve(self):

        self.registry.approve(
            "candidate-v2",
            "synthetic-reviewer",
            "d" * 64,
        )

    def approved_candidate(self):

        self.candidate()
        self.evaluate()
        self.approve()

    def test_baseline_registration(self):

        state = self.registry.snapshot()

        self.assertEqual(
            state["active_version"],
            "baseline-v1",
        )

    def test_candidate_registration(self):

        self.candidate()

        self.assertEqual(
            self.registry.snapshot()["models"]
            ["candidate-v2"]["status"],
            "registered",
        )

    def test_duplicate_version(self):

        with self.assertRaises(ValueError):

            self.registry.register(
                "baseline-v1",
                "another-model",
                "b" * 64,
            )

    def test_duplicate_digest(self):

        with self.assertRaises(ValueError):

            self.registry.register(
                "another-version",
                "another-model",
                "a" * 64,
            )

    def test_invalid_version(self):

        with self.assertRaises(ValueError):

            self.registry.register(
                "../invalid",
                "synthetic-model",
                "b" * 64,
            )

    def test_invalid_digest(self):

        with self.assertRaises(ValueError):

            self.registry.register(
                "candidate-v2",
                "synthetic-model",
                "invalid",
            )

    def test_second_baseline_rejected(self):

        with self.assertRaises(ValueError):

            self.registry.register(
                "baseline-v2",
                "another-baseline",
                "b" * 64,
                baseline=True,
            )

    def test_candidate_does_not_activate(self):

        self.candidate()

        self.assertEqual(
            self.registry.snapshot()["active_version"],
            "baseline-v1",
        )

    def test_unevaluated_candidate_rejected(self):

        self.candidate()

        with self.assertRaises(ValueError):
            self.approve()

    def test_failed_evaluation(self):

        self.candidate()
        self.evaluate(False)

        self.assertEqual(
            self.registry.snapshot()["models"]
            ["candidate-v2"]["status"],
            "rejected",
        )

    def test_failed_candidate_cannot_be_approved(self):

        self.candidate()
        self.evaluate(False)

        with self.assertRaises(ValueError):
            self.approve()

    def test_evaluation_does_not_activate(self):

        self.candidate()
        self.evaluate()

        self.assertEqual(
            self.registry.snapshot()["active_version"],
            "baseline-v1",
        )

    def test_approval_does_not_activate(self):

        self.approved_candidate()

        self.assertEqual(
            self.registry.snapshot()["active_version"],
            "baseline-v1",
        )

    def test_missing_reviewer(self):

        self.candidate()
        self.evaluate()

        with self.assertRaises(ValueError):

            self.registry.approve(
                "candidate-v2",
                "",
                "d" * 64,
            )

    def test_activation_requires_confirmation(self):

        self.approved_candidate()

        with self.assertRaises(ValueError):
            self.registry.activate("candidate-v2")

    def test_unapproved_activation_rejected(self):

        self.candidate()

        with self.assertRaises(ValueError):

            self.registry.activate(
                "candidate-v2",
                confirmed=True,
            )

    def test_approved_activation(self):

        self.approved_candidate()

        self.registry.activate(
            "candidate-v2",
            confirmed=True,
        )

        self.assertEqual(
            self.registry.snapshot()["active_version"],
            "candidate-v2",
        )

    def test_activation_idempotent(self):

        self.assertFalse(
            self.registry.activate(
                "baseline-v1",
                confirmed=True,
            )
        )

    def test_rollback_requires_confirmation(self):

        with self.assertRaises(ValueError):
            self.registry.rollback()

    def test_rollback_without_previous_model(self):

        with self.assertRaises(ValueError):

            self.registry.rollback(
                confirmed=True,
            )

    def test_successful_rollback(self):

        self.approved_candidate()

        self.registry.activate(
            "candidate-v2",
            confirmed=True,
        )

        self.assertEqual(
            self.registry.rollback(
                confirmed=True,
            ),
            "baseline-v1",
        )

        self.assertEqual(
            self.registry.snapshot()["active_version"],
            "baseline-v1",
        )

    def test_persistence(self):

        self.approved_candidate()

        restored = ModelRegistry(self.path)

        self.assertEqual(
            restored.snapshot()["models"]
            ["candidate-v2"]["status"],
            "approved",
        )

    def test_audit_history(self):

        self.approved_candidate()

        self.registry.activate(
            "candidate-v2",
            confirmed=True,
        )

        self.registry.rollback(
            confirmed=True,
        )

        actions = [
            event["action"]
            for event in
            self.registry.snapshot()["history"]
        ]

        self.assertEqual(
            actions,
            [
                "registered",
                "registered",
                "evaluated",
                "approved",
                "activated",
                "rolled_back",
            ],
        )

    def test_corrupted_registry_fails_closed(self):

        self.path.write_text(
            "invalid json"
        )

        with self.assertRaises(ValueError):
            self.registry.snapshot()

    def test_self_comparison_rejected(self):

        self.candidate()

        with self.assertRaises(ValueError):

            self.registry.record_evaluation(
                "candidate-v2",
                "candidate-v2",
                "c" * 64,
                True,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
