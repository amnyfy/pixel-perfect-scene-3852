import unittest

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from interview_security import security_timeline


class IntegrityTimelineTests(unittest.TestCase):

    def setUp(self):
        self.started = datetime.now(timezone.utc)

    def timeline(self, started_at, heartbeat, events=None, total=None):
        interview = SimpleNamespace(
            id="test-interview",
            started_at=started_at,
        )

        db = MagicMock()

        events = events or []

        event_result = MagicMock()
        event_result.mappings.return_value.all.return_value = events

        state_result = MagicMock()
        state_result.mappings.return_value.first.return_value = (
            {"last_heartbeat": heartbeat}
            if heartbeat is not None else None
        )

        total_result = MagicMock()
        total_result.scalar_one.return_value = (
            len(events) if total is None else total
        )

        db.execute.side_effect = [
            event_result,
            state_result,
            total_result,
        ]

        with patch(
            "interview_security.owned_interview",
            return_value=interview,
        ):
            return security_timeline(
                "test-interview",
                user=SimpleNamespace(id="test-user"),
                db=db,
            )

    def test_no_monitoring_record(self):
        result = self.timeline(self.started, None)
        self.assertFalse(result["monitoring_observed"])

    def test_pre_interview_only(self):
        result = self.timeline(None, self.started)
        self.assertFalse(result["monitoring_observed"])

    def test_heartbeat_before_start(self):
        result = self.timeline(
            self.started,
            self.started - timedelta(seconds=5),
        )
        self.assertFalse(result["monitoring_observed"])

    def test_heartbeat_after_start(self):
        result = self.timeline(
            self.started,
            self.started + timedelta(seconds=5),
        )
        self.assertTrue(result["monitoring_observed"])

    def test_heartbeat_at_start(self):
        result = self.timeline(self.started, self.started)
        self.assertTrue(result["monitoring_observed"])

    def test_event_order_and_type_preserved(self):
        events = [
            {
                "id": 2,
                "event_type": "heartbeat_interrupted",
                "created_at": self.started + timedelta(seconds=30),
            },
            {
                "id": 1,
                "event_type": "browser_tab_hidden",
                "created_at": self.started + timedelta(seconds=2),
            },
        ]

        result = self.timeline(
            self.started,
            self.started + timedelta(seconds=35),
            events,
        )

        self.assertEqual(
            [event["id"] for event in result["events"]],
            [1, 2],
        )

        self.assertEqual(
            result["events"][0]["type"],
            "browser_tab_hidden",
        )

    def test_truncation_preserved(self):
        result = self.timeline(
            self.started,
            self.started,
            total=201,
        )

        self.assertTrue(result["truncated"])
        self.assertEqual(result["total_events"], 201)


if __name__ == "__main__":
    unittest.main()
