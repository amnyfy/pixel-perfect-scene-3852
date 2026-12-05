"""Short-lived, single-use WebAuthn challenges."""

import secrets
import time

from dataclasses import dataclass
from threading import Lock


@dataclass(frozen=True)
class Challenge:
    value: bytes
    expires_at: float


class ChallengeStore:

    def __init__(
        self,
        ttl=120,
        capacity=1000,
        clock=time.monotonic,
    ):
        self.ttl = ttl
        self.capacity = capacity
        self.clock = clock
        self.lock = Lock()
        self.entries = {}

    def issue(self, key):
        with self.lock:
            now = self.clock()

            self.entries = {
                k: v
                for k, v in self.entries.items()
                if v.expires_at > now
            }

            if (
                key not in self.entries
                and len(self.entries) >= self.capacity
            ):
                raise RuntimeError(
                    "Challenge capacity reached."
                )

            value = secrets.token_bytes(32)

            self.entries[key] = Challenge(
                value=value,
                expires_at=now + self.ttl,
            )

            return value

    def consume(self, key):
        with self.lock:
            challenge = self.entries.pop(
                key, None
            )

            if challenge is None:
                return None

            if challenge.expires_at <= self.clock():
                return None

            return challenge.value


challenges = ChallengeStore()
