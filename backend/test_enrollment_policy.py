import unittest

from pydantic import ValidationError

from enrollment_policy import (
    POLICY_VERSION,
    EnrollmentConsent,
    validate_consent,
    enrollment_status,
)


class EnrollmentPolicyTests(unittest.TestCase):

    def request(self, consent=True, version=POLICY_VERSION):
        return EnrollmentConsent(
            consent=consent,
            policy_version=version,
        )

    def test_valid_consent(self):
        self.assertTrue(
            validate_consent(self.request())
        )

    def test_refused_consent(self):
        with self.assertRaises(ValueError):
            validate_consent(self.request(False))

    def test_old_policy(self):
        with self.assertRaises(ValueError):
            validate_consent(
                self.request(version="old")
            )

    def test_string_consent_rejected(self):
        with self.assertRaises(ValidationError):
            self.request(consent="true")

    def test_integer_consent_rejected(self):
        with self.assertRaises(ValidationError):
            self.request(consent=1)

    def test_missing_consent_rejected(self):
        with self.assertRaises(ValidationError):
            EnrollmentConsent(
                policy_version=POLICY_VERSION
            )

    def test_extra_fields_rejected(self):
        with self.assertRaises(ValidationError):
            EnrollmentConsent(
                consent=True,
                policy_version=POLICY_VERSION,
                user_id="another-user",
            )

    def test_not_enrolled(self):
        self.assertEqual(
            enrollment_status(None),
            "not_enrolled",
        )

    def test_active_consent(self):
        self.assertEqual(
            enrollment_status({
                "policy_version": POLICY_VERSION,
                "withdrawn_at": None,
            }),
            "consent_recorded",
        )

    def test_withdrawn_consent(self):
        self.assertEqual(
            enrollment_status({
                "policy_version": POLICY_VERSION,
                "withdrawn_at": "timestamp",
            }),
            "withdrawn",
        )

    def test_policy_upgrade(self):
        self.assertEqual(
            enrollment_status({
                "policy_version": "old",
                "withdrawn_at": None,
            }),
            "consent_required",
        )


if __name__ == "__main__":
    unittest.main()
