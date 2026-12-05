"""Short-lived camera readiness observations.

Not identity recognition or validated liveness.
No images or biometric templates are retained.
"""

import time

from dataclasses import dataclass
from threading import Lock


MAX_AGE = 10.0
MIN_INTERVAL = 0.7
REQUIRED_OBSERVATIONS = 3
MAX_SESSIONS = 1000


@dataclass(frozen=True)
class ObservationState:
    count: int
    observed_at: float


class PassiveSessionStore:

    def __init__(
        self,
        clock=time.monotonic,
        capacity=MAX_SESSIONS,
    ):
        if capacity < 1:
            raise ValueError("Invalid capacity.")

        self.clock = clock
        self.capacity = capacity
        self.lock = Lock()
        self.states = {}

    @staticmethod
    def key(user_id, interview_id):
        return str(user_id), str(interview_id)

    def clear(self, user_id, interview_id):
        with self.lock:
            self.states.pop(
                self.key(user_id, interview_id),
                None,
            )

    def clear_user(self, user_id):
        with self.lock:
            keys = [
                key for key in self.states
                if key[0] == str(user_id)
            ]

            for key in keys:
                self.states.pop(key, None)

    def record(
        self,
        user_id,
        interview_id,
        camera_ready,
    ):
        if type(camera_ready) is not bool:
            raise ValueError("Invalid readiness.")

        key = self.key(user_id, interview_id)

        with self.lock:
            now = self.clock()

            expired = [
                k for k, state in self.states.items()
                if not (
                    0 <= now - state.observed_at <= MAX_AGE
                )
            ]

            for old_key in expired:
                self.states.pop(old_key, None)

            if not camera_ready:
                self.states.pop(key, None)
                return False

            previous = self.states.get(key)

            if previous is not None:
                elapsed = now - previous.observed_at

                if elapsed < MIN_INTERVAL:
                    return (
                        previous.count >= REQUIRED_OBSERVATIONS
                    )

            if (
                key not in self.states
                and len(self.states) >= self.capacity
            ):
                return False

            count = min(
                REQUIRED_OBSERVATIONS,
                previous.count + 1 if previous else 1,
            )

            self.states[key] = ObservationState(
                count=count,
                observed_at=now,
            )

            return count >= REQUIRED_OBSERVATIONS

    def ready(self, user_id, interview_id):

        key = self.key(user_id, interview_id)

        with self.lock:
            state = self.states.get(key)

            if state is None:
                return False

            age = self.clock() - state.observed_at

            return (
                0 <= age <= MAX_AGE
                and state.count >= REQUIRED_OBSERVATIONS
            )


passive_sessions = PassiveSessionStore()
