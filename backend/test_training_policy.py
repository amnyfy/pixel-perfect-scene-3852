import unittest
from types import SimpleNamespace

from pydantic import ValidationError

from training_policy import (
    POLICY_VERSION,
    ConsentUpdate,
    consent_is_active,
    serialize_consent,
)


class TrainingPolicyTests(unittest.TestCase):

    def test_missing_consent_disabled(self):
        self.assertFalse(consent_is_active(None))

    def test_explicit_consent_enabled(self):
        consent = SimpleNamespace(
            enabled=True,
            policy_version=POLICY_VERSION,
        )
        self.assertTrue(consent_is_active(consent))

    def test_withdrawn_consent_disabled(self):
        consent = SimpleNamespace(
            enabled=False,
            policy_version=POLICY_VERSION,
        )
        self.assertFalse(consent_is_active(consent))

    def test_old_policy_disabled(self):
        consent = SimpleNamespace(
            enabled=True,
            policy_version="0.9",
        )
        self.assertFalse(consent_is_active(consent))

    def test_default_response(self):
        response = serialize_consent(None)

        self.assertFalse(response.enabled)
        self.assertIsNone(response.updated_at)
        self.assertIsNone(
            response.accepted_policy_version
        )

    def test_enable_request(self):
        data = ConsentUpdate(
            enabled=True,
            policy_version=POLICY_VERSION,
        )
        self.assertTrue(data.enabled)

    def test_withdraw_request(self):
        data = ConsentUpdate(
            enabled=False,
            policy_version=POLICY_VERSION,
        )
        self.assertFalse(data.enabled)

    def test_string_boolean_rejected(self):
        with self.assertRaises(ValidationError):
            ConsentUpdate(
                enabled="true",
                policy_version=POLICY_VERSION,
            )

    def test_integer_boolean_rejected(self):
        with self.assertRaises(ValidationError):
            ConsentUpdate(
                enabled=1,
                policy_version=POLICY_VERSION,
            )

    def test_account_injection_rejected(self):
        with self.assertRaises(ValidationError):
            ConsentUpdate(
                enabled=True,
                policy_version=POLICY_VERSION,
                user_id="another-account",
            )

    def test_missing_policy_rejected(self):
        with self.assertRaises(ValidationError):
            ConsentUpdate(enabled=True)

    def test_missing_decision_rejected(self):
        with self.assertRaises(ValidationError):
            ConsentUpdate(
                policy_version=POLICY_VERSION
            )

    def test_empty_policy_rejected(self):
        with self.assertRaises(ValidationError):
            ConsentUpdate(
                enabled=True,
                policy_version="",
            )

    def test_oversized_policy_rejected(self):
        with self.assertRaises(ValidationError):
            ConsentUpdate(
                enabled=True,
                policy_version="x" * 31,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
