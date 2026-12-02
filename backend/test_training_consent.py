import unittest
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select, delete, func

from main import app
from database import SessionLocal
from models import User
from security import (
    hash_password,
    create_access_token,
)
from training_models import (
    TrainingConsent,
    TrainingConsentEvent,
)
from training_policy import POLICY_VERSION


class TrainingConsentTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.ids = [
            str(uuid4()),
            str(uuid4()),
        ]

        hashed = hash_password(str(uuid4()))

        with SessionLocal() as db:
            for uid in cls.ids:
                db.add(User(
                    id=uid,
                    name="Synthetic consent test",
                    email=f"{uid}@example.invalid",
                    password_hash=hashed,
                ))
            db.commit()

        cls.addClassCleanup(cls.cleanup_accounts)

        cls.client = TestClient(app)
        cls.addClassCleanup(cls.client.close)

        cls.headers = [
            {
                "Authorization":
                f"Bearer {create_access_token(uid)}"
            }
            for uid in cls.ids
        ]

    @classmethod
    def cleanup_accounts(cls):
        with SessionLocal() as db:
            db.execute(
                delete(User).where(
                    User.id.in_(cls.ids)
                )
            )
            db.commit()

    def setUp(self):
        with SessionLocal() as db:
            db.execute(
                delete(TrainingConsentEvent).where(
                    TrainingConsentEvent.user_id.in_(
                        self.ids
                    )
                )
            )
            db.execute(
                delete(TrainingConsent).where(
                    TrainingConsent.user_id.in_(
                        self.ids
                    )
                )
            )
            db.commit()

    def get(self, account=0):
        return self.client.get(
            "/api/training/consent",
            headers=self.headers[account],
        )

    def put(
        self,
        enabled,
        account=0,
        version=POLICY_VERSION,
    ):
        return self.client.put(
            "/api/training/consent",
            headers=self.headers[account],
            json={
                "enabled": enabled,
                "policy_version": version,
            },
        )

    def event_count(self, account=0):
        with SessionLocal() as db:
            return db.scalar(
                select(func.count())
                .select_from(TrainingConsentEvent)
                .where(
                    TrainingConsentEvent.user_id
                    == self.ids[account]
                )
            )

    def test_unauthenticated_read(self):
        response = self.client.get(
            "/api/training/consent"
        )
        self.assertEqual(response.status_code, 401)

    def test_unauthenticated_update(self):
        response = self.client.put(
            "/api/training/consent",
            json={
                "enabled": True,
                "policy_version": POLICY_VERSION,
            },
        )
        self.assertEqual(response.status_code, 401)

    def test_default_disabled(self):
        response = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["enabled"])

    def test_enable_and_persist(self):
        response = self.put(True)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["enabled"])

        with SessionLocal() as db:
            consent = db.get(
                TrainingConsent, self.ids[0]
            )
            self.assertTrue(consent.enabled)

    def test_withdraw(self):
        self.assertEqual(
            self.put(True).status_code, 200
        )
        response = self.put(False)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["enabled"])
        self.assertFalse(self.get().json()["enabled"])

    def test_account_isolation(self):
        self.assertEqual(
            self.put(True, account=0).status_code,
            200,
        )
        self.assertFalse(
            self.get(account=1).json()["enabled"]
        )

    def test_stale_policy_rejected(self):
        response = self.put(True, version="0.1")
        self.assertEqual(response.status_code, 409)

    def test_withdrawal_with_old_version(self):
        self.assertEqual(
            self.put(True).status_code, 200
        )
        response = self.put(False, version="0.1")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()["enabled"])

    def test_duplicate_enable_idempotent(self):
        self.assertEqual(
            self.put(True).status_code, 200
        )
        self.assertEqual(
            self.put(True).status_code, 200
        )
        self.assertEqual(self.event_count(), 1)

    def test_duplicate_withdrawal_idempotent(self):
        self.assertEqual(
            self.put(True).status_code, 200
        )
        self.assertEqual(
            self.put(False).status_code, 200
        )
        self.assertEqual(
            self.put(False).status_code, 200
        )
        self.assertEqual(self.event_count(), 2)

    def test_default_withdrawal_no_event(self):
        self.assertEqual(
            self.put(False).status_code, 200
        )
        self.assertEqual(self.event_count(), 0)

    def test_client_account_id_rejected(self):
        response = self.client.put(
            "/api/training/consent",
            headers=self.headers[0],
            json={
                "enabled": True,
                "policy_version": POLICY_VERSION,
                "user_id": self.ids[1],
            },
        )
        self.assertEqual(response.status_code, 422)

    def test_cascade_deletion(self):
        self.assertEqual(
            self.put(True).status_code, 200
        )

        with SessionLocal() as db:
            db.execute(
                delete(User).where(
                    User.id == self.ids[0]
                )
            )

            self.assertIsNone(
                db.get(TrainingConsent, self.ids[0])
            )

            count = db.scalar(
                select(func.count())
                .select_from(TrainingConsentEvent)
                .where(
                    TrainingConsentEvent.user_id
                    == self.ids[0]
                )
            )

            self.assertEqual(count, 0)
            db.rollback()


if __name__ == "__main__":
    unittest.main(verbosity=2)
