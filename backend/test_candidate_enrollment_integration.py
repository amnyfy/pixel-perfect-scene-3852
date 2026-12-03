"""Enrollment API integration tests with synthetic accounts."""

import asyncio
import unittest
from uuid import uuid4

import httpx
from sqlalchemy import text

from main import app
from database import SessionLocal
from models import User
from security import (
    create_access_token,
    hash_password,
)
from enrollment_policy import POLICY_VERSION


BASE = "/api/candidate-enrollment"


class CandidateEnrollmentIntegrationTests(
    unittest.IsolatedAsyncioTestCase
):

    async def asyncSetUp(self):
        self.ids = []
        self.addAsyncCleanup(self.cleanup)

        with SessionLocal() as db:
            for label in ("A", "B"):
                uid = str(uuid4())

                user = User(
                    id=uid,
                    name=f"Synthetic Candidate {label}",
                    email=f"{uid}@example.invalid",
                    password_hash=hash_password(
                        uuid4().hex
                    ),
                )

                db.add(user)
                self.ids.append(uid)

            db.commit()

        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
        )

        self.addAsyncCleanup(self.client.aclose)

        self.headers = [
            {
                "Authorization":
                    "Bearer " + create_access_token(uid)
            }
            for uid in self.ids
        ]

    async def cleanup(self):
        with SessionLocal() as db:
            for uid in self.ids:
                db.execute(
                    text(
                        "DELETE FROM users "
                        "WHERE id = :uid"
                    ),
                    {"uid": uid},
                )

            db.commit()

            for uid in self.ids:
                count = db.execute(
                    text("""
                        SELECT COUNT(*)
                        FROM candidate_enrollments
                        WHERE user_id = :uid
                    """),
                    {"uid": uid},
                ).scalar_one()

                self.assertEqual(count, 0)

    async def status(self, account=0):
        return await self.client.get(
            BASE + "/status",
            headers=self.headers[account],
        )

    async def consent(self, account=0, **overrides):
        payload = {
            "consent": True,
            "policy_version": POLICY_VERSION,
            **overrides,
        }

        return await self.client.post(
            BASE + "/consent",
            headers=self.headers[account],
            json=payload,
        )

    async def withdraw(self, account=0):
        return await self.client.delete(
            BASE + "/consent",
            headers=self.headers[account],
        )

    async def test_unauthenticated_status(self):
        response = await self.client.get(
            BASE + "/status"
        )
        self.assertEqual(response.status_code, 401)

    async def test_unauthenticated_consent(self):
        response = await self.client.post(
            BASE + "/consent",
            json={
                "consent": True,
                "policy_version": POLICY_VERSION,
            },
        )
        self.assertEqual(response.status_code, 401)

    async def test_unauthenticated_withdrawal(self):
        response = await self.client.delete(
            BASE + "/consent"
        )
        self.assertEqual(response.status_code, 401)

    async def test_invalid_token(self):
        response = await self.client.get(
            BASE + "/status",
            headers={
                "Authorization": "Bearer invalid"
            },
        )
        self.assertEqual(response.status_code, 401)

    async def test_initial_status(self):
        response = await self.status()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["status"],
            "not_enrolled",
        )

    async def test_consent_persistence(self):
        response = await self.consent()

        self.assertEqual(response.status_code, 200)

        with SessionLocal() as db:
            record = db.execute(
                text("""
                    SELECT policy_version,
                           consent_at,
                           withdrawn_at
                    FROM candidate_enrollments
                    WHERE user_id = :uid
                """),
                {"uid": self.ids[0]},
            ).mappings().one()

            self.assertEqual(
                record["policy_version"],
                POLICY_VERSION,
            )

            self.assertIsNotNone(
                record["consent_at"]
            )

            self.assertIsNone(
                record["withdrawn_at"]
            )

        status = (await self.status()).json()

        self.assertEqual(
            status["status"],
            "consent_recorded",
        )

    async def test_consent_not_identity_verification(self):
        response = await self.consent()

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            response.json()["identity_verified"]
        )
        self.assertFalse(
            response.json()["biometric_enrolled"]
        )

        status = (await self.status()).json()

        self.assertFalse(
            status["identity_verified"]
        )
        self.assertFalse(
            status["biometric_enrolled"]
        )

    async def test_refused_consent(self):
        response = await self.consent(
            consent=False
        )

        self.assertEqual(response.status_code, 422)

        self.assertEqual(
            (await self.status()).json()["status"],
            "not_enrolled",
        )

    async def test_outdated_policy(self):
        response = await self.consent(
            policy_version="outdated"
        )
        self.assertEqual(response.status_code, 422)

    async def test_cross_account_isolation(self):
        self.assertEqual(
            (await self.consent(0)).status_code,
            200,
        )

        self.assertEqual(
            (await self.status(1)).json()["status"],
            "not_enrolled",
        )

        self.assertEqual(
            (await self.withdraw(1)).status_code,
            200,
        )

        self.assertEqual(
            (await self.status(0)).json()["status"],
            "consent_recorded",
        )

    async def test_user_id_override_rejected(self):
        response = await self.consent(
            user_id=self.ids[1]
        )

        self.assertEqual(response.status_code, 422)

        self.assertEqual(
            (await self.status(1)).json()["status"],
            "not_enrolled",
        )

    async def test_repeated_consent_idempotent(self):
        self.assertEqual(
            (await self.consent()).status_code,
            200,
        )

        first = (await self.status()).json()

        self.assertEqual(
            (await self.consent()).status_code,
            200,
        )

        second = (await self.status()).json()

        self.assertEqual(
            first["consent_at"],
            second["consent_at"],
        )

    async def test_withdrawal(self):
        self.assertEqual(
            (await self.consent()).status_code,
            200,
        )

        self.assertEqual(
            (await self.withdraw()).status_code,
            200,
        )

        status = (await self.status()).json()

        self.assertEqual(
            status["status"],
            "withdrawn",
        )

        self.assertFalse(
            status["identity_verified"]
        )

    async def test_repeated_withdrawal(self):
        self.assertEqual(
            (await self.consent()).status_code,
            200,
        )

        for _ in range(2):
            self.assertEqual(
                (await self.withdraw()).status_code,
                200,
            )

        self.assertEqual(
            (await self.status()).json()["status"],
            "withdrawn",
        )

    async def test_reenrollment(self):
        self.assertEqual(
            (await self.consent()).status_code,
            200,
        )

        self.assertEqual(
            (await self.withdraw()).status_code,
            200,
        )

        self.assertEqual(
            (await self.consent()).status_code,
            200,
        )

        self.assertEqual(
            (await self.status()).json()["status"],
            "consent_recorded",
        )


if __name__ == "__main__":
    unittest.main()
