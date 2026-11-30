"""Short-lived server-side face observations.

Observations are monitoring signals, not identity
verification or proof of physical presence.
"""

import time
from dataclasses import dataclass
from threading import Lock

FACE_MAX_AGE = 10.0
MAX_OBSERVATIONS = 2000

VALID_STATUSES = {
    "no_face",
    "single_face",
    "multiple_faces",
    "unavailable",
}


@dataclass(frozen=True)
class FaceObservation:
    status: str
    observed_at: float


class FaceObservationStore:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.lock = Lock()
        self.observations = {}

    @staticmethod
    def key(user_id, interview_id):
        return str(user_id), str(interview_id)

    def record(self, user_id, interview_id, status):
        if status not in VALID_STATUSES:
            raise ValueError("Invalid face observation status.")

        key = self.key(user_id, interview_id)

        with self.lock:
            now = self.clock()

            expired = [
                k for k, value in self.observations.items()
                if now - value.observed_at > FACE_MAX_AGE
            ]

            for k in expired:
                self.observations.pop(k, None)

            if (
                key not in self.observations
                and len(self.observations) >= MAX_OBSERVATIONS
            ):
                oldest = min(
                    self.observations,
                    key=lambda k: self.observations[k].observed_at,
                )
                self.observations.pop(oldest, None)

            self.observations[key] = FaceObservation(
                status=status,
                observed_at=now,
            )

    def ready(self, user_id, interview_id):
        key = self.key(user_id, interview_id)

        with self.lock:
            observation = self.observations.get(key)

            if observation is None:
                return False

            age = self.clock() - observation.observed_at

            return (
                observation.status == "single_face"
                and 0 <= age <= FACE_MAX_AGE
            )

    def clear(self, user_id, interview_id):
        with self.lock:
            self.observations.pop(
                self.key(user_id, interview_id),
                None,
            )


face_observations = FaceObservationStore()
