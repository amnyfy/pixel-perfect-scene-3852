"""Automated presence challenge policy.

This is a basic movement challenge, not biometric
identity verification or certified anti-spoofing.
"""

import hashlib
import secrets

VALID_MOVEMENTS = {
    "forward",
    "image_left",
    "image_right",
    "transition",
    "unavailable",
}

REQUIRED_MATCHES = 2
MAX_FRAME_HASHES = 128


def create_sequence():
    turns = [
        secrets.choice(["image_left", "image_right"])
        for _ in range(3)
    ]

    # Ensure both directions are represented.
    if len(set(turns)) == 1:
        turns[-1] = (
            "image_right"
            if turns[0] == "image_left"
            else "image_left"
        )

    sequence = ["forward"]

    for turn in turns:
        sequence.extend([turn, "forward"])

    return sequence


def valid_observation(result):
    if not isinstance(result, dict):
        return False

    count = result.get("face_count")
    movement = result.get("movement")

    if type(count) is not int or not 0 <= count <= 2:
        return False

    if not isinstance(movement, str):
        return False

    if movement not in VALID_MOVEMENTS:
        return False

    if count != 1 and movement != "unavailable":
        return False

    return True


def register_frame(state, data):
    digest = hashlib.sha256(data).hexdigest()

    hashes = state.setdefault("frame_hashes", set())

    if digest in hashes:
        return False

    if len(hashes) >= MAX_FRAME_HASHES:
        return False

    hashes.add(digest)
    return True


def advance_challenge(state, result):
    if not valid_observation(result):
        raise ValueError("Invalid movement observation.")

    if state["index"] >= len(state["sequence"]):
        return True

    expected = state["sequence"][state["index"]]

    if (
        result["face_count"] == 1
        and result["movement"] == expected
    ):
        state["matches"] += 1
    else:
        state["matches"] = 0

    if state["matches"] >= REQUIRED_MATCHES:
        state["index"] += 1
        state["matches"] = 0

    return state["index"] >= len(state["sequence"])
