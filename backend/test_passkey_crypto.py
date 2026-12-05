import base64
import hashlib
import json
import secrets
import unittest

import cbor2

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

from webauthn import verify_authentication_response
from webauthn.helpers.exceptions import WebAuthnException


def encode(data):
    return base64.urlsafe_b64encode(
        data
    ).rstrip(b"=").decode()


class PasskeyCryptoTests(unittest.TestCase):

    def setUp(self):
        self.rp_id = "localhost"
        self.origin = "http://localhost:8081"

        self.challenge = secrets.token_bytes(32)
        self.credential_id = secrets.token_bytes(32)

        self.private_key = ec.generate_private_key(
            ec.SECP256R1()
        )

        numbers = (
            self.private_key.public_key()
            .public_numbers()
        )

        self.public_key = cbor2.dumps({
            1: 2,
            3: -7,
            -1: 1,
            -2: numbers.x.to_bytes(32, "big"),
            -3: numbers.y.to_bytes(32, "big"),
        })

    def credential(
        self,
        origin=None,
        challenge=None,
        rp_id=None,
        flags=5,
        counter=1,
        signing_key=None,
    ):
        client_data = json.dumps({
            "type": "webauthn.get",
            "challenge": encode(
                challenge or self.challenge
            ),
            "origin": origin or self.origin,
            "crossOrigin": False,
        }).encode()

        authenticator_data = (
            hashlib.sha256(
                (rp_id or self.rp_id).encode()
            ).digest()
            + bytes([flags])
            + counter.to_bytes(4, "big")
        )

        signature = (
            signing_key or self.private_key
        ).sign(
            authenticator_data
            + hashlib.sha256(client_data).digest(),
            ec.ECDSA(hashes.SHA256()),
        )

        return {
            "id": encode(self.credential_id),
            "rawId": encode(self.credential_id),
            "type": "public-key",
            "response": {
                "clientDataJSON": encode(client_data),
                "authenticatorData": encode(
                    authenticator_data
                ),
                "signature": encode(signature),
            },
        }

    def verify(self, credential, counter=0):
        return verify_authentication_response(
            credential=credential,
            expected_challenge=self.challenge,
            expected_rp_id=self.rp_id,
            expected_origin=self.origin,
            credential_public_key=self.public_key,
            credential_current_sign_count=counter,
            require_user_verification=True,
        )

    def test_valid_signature(self):
        result = self.verify(self.credential())

        self.assertEqual(
            result.new_sign_count, 1
        )

    def test_wrong_origin(self):
        with self.assertRaises(WebAuthnException):
            self.verify(self.credential(
                origin="https://example.invalid"
            ))

    def test_wrong_challenge(self):
        with self.assertRaises(WebAuthnException):
            self.verify(self.credential(
                challenge=secrets.token_bytes(32)
            ))

    def test_wrong_relying_party(self):
        with self.assertRaises(WebAuthnException):
            self.verify(self.credential(
                rp_id="example.invalid"
            ))

    def test_missing_user_verification(self):
        with self.assertRaises(WebAuthnException):
            self.verify(self.credential(flags=1))

    def test_missing_user_presence(self):
        with self.assertRaises(WebAuthnException):
            self.verify(self.credential(flags=4))

    def test_invalid_signature(self):
        other_key = ec.generate_private_key(
            ec.SECP256R1()
        )

        with self.assertRaises(WebAuthnException):
            self.verify(self.credential(
                signing_key=other_key
            ))

    def test_repeated_counter(self):
        with self.assertRaises(WebAuthnException):
            self.verify(
                self.credential(counter=1),
                counter=1,
            )

    def test_decreasing_counter(self):
        with self.assertRaises(WebAuthnException):
            self.verify(
                self.credential(counter=1),
                counter=2,
            )

    def test_increasing_counter(self):
        result = self.verify(
            self.credential(counter=3),
            counter=2,
        )

        self.assertEqual(
            result.new_sign_count, 3
        )

    def test_zero_counter_authenticator(self):
        result = self.verify(
            self.credential(counter=0),
            counter=0,
        )

        self.assertEqual(
            result.new_sign_count, 0
        )


if __name__ == "__main__":
    unittest.main()
