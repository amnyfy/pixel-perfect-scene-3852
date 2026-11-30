import unittest

from presence_policy import (
    create_sequence,
    valid_observation,
    register_frame,
    advance_challenge,
    MAX_FRAME_HASHES,
)


class PresencePolicyTests(unittest.TestCase):

    def setUp(self):
        self.state = {
            "sequence": ["forward", "image_left", "forward"],
            "index": 0,
            "matches": 0,
            "frame_hashes": set(),
        }

    def observation(self, movement="forward", count=1):
        return {
            "face_count": count,
            "movement": movement,
        }

    def test_sequence_length(self):
        self.assertEqual(len(create_sequence()), 7)

    def test_sequence_structure(self):
        for _ in range(100):
            sequence = create_sequence()

            self.assertEqual(
                sequence[::2],
                ["forward"] * 4,
            )

            self.assertIn("image_left", sequence)
            self.assertIn("image_right", sequence)

    def test_valid_single_face(self):
        self.assertTrue(
            valid_observation(self.observation())
        )

    def test_valid_no_face(self):
        self.assertTrue(
            valid_observation(
                self.observation("unavailable", 0)
            )
        )

    def test_valid_multiple_faces(self):
        self.assertTrue(
            valid_observation(
                self.observation("unavailable", 2)
            )
        )

    def test_invalid_face_count(self):
        for count in [-1, 3, True, "1", None]:
            self.assertFalse(
                valid_observation(
                    self.observation(count=count)
                )
            )

    def test_invalid_movement(self):
        for movement in ["invalid", None, [], {}]:
            self.assertFalse(
                valid_observation(
                    self.observation(movement)
                )
            )

    def test_inconsistent_observation(self):
        self.assertFalse(
            valid_observation(
                self.observation("forward", 0)
            )
        )

    def test_invalid_response_type(self):
        self.assertFalse(valid_observation([]))

    def test_first_frame(self):
        self.assertTrue(
            register_frame(self.state, b"frame1")
        )

    def test_duplicate_frame(self):
        register_frame(self.state, b"frame1")

        self.assertFalse(
            register_frame(self.state, b"frame1")
        )

    def test_distinct_frames(self):
        self.assertTrue(
            register_frame(self.state, b"frame1")
        )

        self.assertTrue(
            register_frame(self.state, b"frame2")
        )

    def test_frame_capacity(self):
        for i in range(MAX_FRAME_HASHES):
            self.assertTrue(
                register_frame(
                    self.state, str(i).encode()
                )
            )

        self.assertFalse(
            register_frame(self.state, b"overflow")
        )

    def test_one_match_not_enough(self):
        advance_challenge(
            self.state, self.observation()
        )

        self.assertEqual(self.state["index"], 0)

    def test_two_matches_advance(self):
        for _ in range(2):
            advance_challenge(
                self.state, self.observation()
            )

        self.assertEqual(self.state["index"], 1)

    def test_wrong_movement_resets(self):
        advance_challenge(
            self.state, self.observation()
        )

        advance_challenge(
            self.state,
            self.observation("image_right"),
        )

        self.assertEqual(self.state["matches"], 0)

    def test_no_face_resets(self):
        advance_challenge(
            self.state, self.observation()
        )

        advance_challenge(
            self.state,
            self.observation("unavailable", 0),
        )

        self.assertEqual(self.state["matches"], 0)

    def test_multiple_faces_reset(self):
        advance_challenge(
            self.state, self.observation()
        )

        advance_challenge(
            self.state,
            self.observation("unavailable", 2),
        )

        self.assertEqual(self.state["matches"], 0)

    def test_complete_challenge(self):
        for movement in self.state["sequence"]:
            for _ in range(2):
                passed = advance_challenge(
                    self.state,
                    self.observation(movement),
                )

        self.assertTrue(passed)

    def test_invalid_observation_rejected(self):
        with self.assertRaises(ValueError):
            advance_challenge(self.state, {})

    def test_completed_challenge_stable(self):
        self.state["index"] = len(
            self.state["sequence"]
        )

        self.assertTrue(
            advance_challenge(
                self.state, self.observation()
            )
        )


if __name__ == "__main__":
    unittest.main()
