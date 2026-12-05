"""Bounded request coordination and duplicate detection."""

from collections import OrderedDict, deque
from contextlib import contextmanager
from hashlib import sha256
from threading import Lock
import time


class PassiveRequestCoordinator:

    def __init__(self, capacity=1000):
        self.capacity = capacity
        self.lock = Lock()
        self.active = set()
        self.history = OrderedDict()

    @contextmanager
    def acquire(self, key):
        with self.lock:
            accepted = (
                key not in self.active
                and len(self.active) < self.capacity
            )

            if accepted:
                self.active.add(key)

        try:
            yield accepted
        finally:
            if accepted:
                with self.lock:
                    self.active.discard(key)

    def distinct(self, key, data):
        digest = sha256(data).digest()

        with self.lock:
            now = time.monotonic()

            expired = [
                k for k, (stamp, _) in self.history.items()
                if now - stamp > 30
            ]

            for old in expired:
                self.history.pop(old, None)

            if key not in self.history:
                if len(self.history) >= self.capacity:
                    self.history.popitem(last=False)

                self.history[key] = (
                    now, deque(maxlen=16)
                )

            _, frames = self.history[key]

            if digest in frames:
                return False

            frames.append(digest)

            self.history[key] = (now, frames)
            self.history.move_to_end(key)

            return True


passive_requests = PassiveRequestCoordinator()
