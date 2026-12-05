import unittest

from datetime import datetime, timezone
from uuid import uuid4
from unittest.mock import patch

import httpx

from sqlalchemy import text

from main import app
from database import SessionLocal
from models import User
from interview_models import Interview
from security import create_access_token, hash_password
from enrollment_policy import POLICY_VERSION
from passive_session_policy import passive_sessions


class PassiveApiTests(unittest.IsolatedAsyncioTestCase):

    async def asyncSetUp(self):
        self.uid = str(uuid4())
        self.other = str(uuid4())
        self.iid = str(uuid4())

        self.addAsyncCleanup(self.cleanup)

        with SessionLocal() as db:
            for uid in (self.uid, self.other):
                db.add(User(
                    id=uid,
                    name="Synthetic Candidate",
                    email=f"{uid}@example.invalid",
                    password_hash=hash_password(uuid4().hex),
                ))

            db.flush()

            db.add(Interview(
                id=self.iid,
                user_id=self.uid,
                role="Software Engineer",
                type="Technical",
                difficulty="Intermediate",
                duration=15,
                scheduled_at=datetime.now(timezone.utc),
                status="scheduled",
                job_description="Python software engineering role.",
            ))

            db.commit()

        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
        )

        self.addAsyncCleanup(self.client.aclose)

        self.headers = {
            "Authorization":
                "Bearer " + create_access_token(self.uid)
        }

        self.other_headers = {
            "Authorization":
                "Bearer " + create_access_token(self.other)
        }

        self.base = (
            f"/api/interviews/{self.iid}"
            "/verification/passive"
        )

    async def cleanup(self):
        passive_sessions.clear_user(self.uid)

        with SessionLocal() as db:
            for uid in (self.uid, self.other):
                db.execute(
                    text("DELETE FROM users WHERE id=:uid"),
                    {"uid": uid},
                )

            db.commit()

    async def consent(self):
        response = await self.client.post(
            "/api/candidate-enrollment/consent",
            headers=self.headers,
            json={
                "consent": True,
                "policy_version": POLICY_VERSION,
            },
        )

        self.assertEqual(response.status_code, 200)

    async def observe(self, headers=None, frame=b"one"):
        return await self.client.post(
            self.base + "/observe",
            headers=self.headers if headers is None else headers,
            files={
                "file": (
                    "frame.jpg",
                    bytes.fromhex("ffd8ff") + frame,
                    "image/jpeg",
                )
            },
        )

    async def test_unauthenticated(self):
        response = await self.observe(headers={})
        self.assertEqual(response.status_code, 401)

    async def test_cross_account(self):
        response = await self.observe(
            headers=self.other_headers
        )
        self.assertEqual(response.status_code, 404)

    async def test_missing_consent(self):
        response = await self.observe()
        self.assertEqual(response.status_code, 403)

    async def test_status_requires_consent(self):
        response = await self.client.get(
            self.base + "/status",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 403)

    async def test_initial_status(self):
        await self.consent()

        response = await self.client.get(
            self.base + "/status",
            headers=self.headers,
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["camera_ready"])

    async def test_withdrawal_clears_state(self):
        await self.consent()

        passive_sessions.record(
            self.uid, self.iid, True
        )

        response = await self.client.delete(
            "/api/candidate-enrollment/consent",
            headers=self.headers,
        )

        self.assertEqual(response.status_code, 200)

        self.assertNotIn(
            (self.uid, self.iid),
            passive_sessions.states,
        )

    async def test_cancellation_clears_state(self):
        await self.consent()

        passive_sessions.record(
            self.uid, self.iid, True
        )

        response = await self.client.patch(
            f"/api/interviews/{self.iid}/cancel",
            headers=self.headers,
        )

        self.assertEqual(response.status_code, 200)

        self.assertNotIn(
            (self.uid, self.iid),
            passive_sessions.states,
        )

    async def test_mocked_worker_and_duplicate(self):
        await self.consent()

        payload = {
            "face_count": 1,
            "face_size": "acceptable",
            "brightness": 120.0,
            "sharpness": 90.0,
            "camera_ready": True,
            "issues": [],
            "identity_verified": False,
            "liveness_verified": False,
            "processing_time_ms": 3.0,
        }

        with patch(
            "passive_verification.httpx.Client"
        ) as worker:

            worker.return_value.__enter__.return_value.post.return_value = (
                httpx.Response(200, json=payload)
            )

            first = await self.observe()
            self.assertEqual(first.status_code, 200)

            duplicate = await self.observe()
            self.assertEqual(duplicate.status_code, 409)

            self.assertFalse(
                passive_sessions.ready(
                    self.uid, self.iid
                )
            )


if __name__ == "__main__":
    unittest.main()
