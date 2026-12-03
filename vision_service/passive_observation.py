"""Bounded, non-identifying frame observations."""

from collections import deque
from hashlib import sha256


class FrameObservationWindow:

    def __init__(self, capacity=16):
        if not 2 <= capacity <= 64:
            raise ValueError("Invalid capacity.")

        self.capacity = capacity
        self.digests = deque(maxlen=capacity)

    def reset(self):
        self.digests.clear()

    def observe(self, frame):
        if not isinstance(frame, bytes):
            raise ValueError("Invalid frame.")

        if not 0 < len(frame) <= 1024 * 1024:
            raise ValueError("Invalid frame size.")

        digest = sha256(frame).digest()

        if digest in self.digests:
            return False

        self.digests.append(digest)

        return True

    @property
    def distinct_count(self):
        return len(self.digests)
