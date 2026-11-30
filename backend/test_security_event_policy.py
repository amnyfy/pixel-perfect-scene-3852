import unittest
from uuid import uuid4

from pydantic import ValidationError

from security_event_policy import (
    SecurityEvent,
    SecurityEventBatch,
    unique_events,
)


class SecurityEventTests(unittest.TestCase):

    def event(self, kind="tab_hidden", event_id=None):
        return SecurityEvent(
            event_id=event_id or uuid4(),
            event_type=kind,
        )

    def test_tab_hidden(self):
        self.assertEqual(
            self.event().event_type,
            "tab_hidden",
        )

    def test_window_blur(self):
        self.event("window_blur")

    def test_fullscreen_exit(self):
        self.event("fullscreen_exit")

    def test_camera_unavailable(self):
        self.event("camera_unavailable")

    def test_security_restored(self):
        self.event("security_restored")

    def test_invalid_event_type(self):
        with self.assertRaises(ValidationError):
            self.event("invalid_event")

    def test_invalid_uuid(self):
        with self.assertRaises(ValidationError):
            self.event(event_id="invalid")

    def test_extra_fields_rejected(self):
        with self.assertRaises(ValidationError):
            SecurityEvent(
                event_id=uuid4(),
                event_type="tab_hidden",
                score=100,
            )

    def test_empty_batch_rejected(self):
        with self.assertRaises(ValidationError):
            SecurityEventBatch(events=[])

    def test_batch_limit(self):
        with self.assertRaises(ValidationError):
            SecurityEventBatch(
                events=[self.event() for _ in range(51)]
            )

    def test_valid_batch(self):
        batch = SecurityEventBatch(
            events=[self.event() for _ in range(50)]
        )
        self.assertEqual(len(batch.events), 50)

    def test_duplicate_event_removed(self):
        event = self.event()
        result = unique_events([event, event])
        self.assertEqual(len(result), 1)

    def test_distinct_events_preserved(self):
        events = [self.event(), self.event()]
        self.assertEqual(unique_events(events), events)

    def test_event_order_preserved(self):
        events = [
            self.event("tab_hidden"),
            self.event("window_blur"),
            self.event("security_restored"),
        ]

        self.assertEqual(
            unique_events(events + events),
            events,
        )


if __name__ == "__main__":
    unittest.main()
