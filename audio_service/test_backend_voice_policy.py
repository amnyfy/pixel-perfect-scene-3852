import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

import numpy as np

from bounded_decoder import (
    decode_bounded,
    AudioDurationExceeded,
)
from transcription_policy import (
    transcription_options,
)


class DecoderTests(unittest.TestCase):

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(
            self.directory.name
        ) / "sample.wav"

    def tearDown(self):
        self.directory.cleanup()

    def create_audio(self, duration, rate=16000):
        count = int(duration * rate)

        samples = (
            np.sin(
                2 * np.pi * 440
                * np.arange(count) / rate
            ) * 12000
        ).astype(np.int16)

        with wave.open(str(self.path), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(rate)
            wav.writeframes(samples.tobytes())

    def test_valid_audio(self):
        self.create_audio(1)

        audio = decode_bounded(self.path)

        self.assertEqual(audio.size, 16000)
        self.assertEqual(audio.dtype, np.float32)

    def test_exact_duration_boundary(self):
        self.create_audio(2)

        audio = decode_bounded(
            self.path, max_duration=2
        )

        self.assertEqual(audio.size, 32000)

    def test_excessive_duration(self):
        self.create_audio(3)

        with self.assertRaises(AudioDurationExceeded):
            decode_bounded(
                self.path, max_duration=2
            )

    def test_resampling(self):
        self.create_audio(1, rate=48000)

        audio = decode_bounded(self.path)

        self.assertEqual(audio.size, 16000)

    def test_corrupt_audio(self):
        self.path.write_bytes(b"invalid audio")

        with self.assertRaises(Exception):
            decode_bounded(self.path)

    def test_invalid_sample_rate(self):
        with self.assertRaises(ValueError):
            decode_bounded(
                self.path, sample_rate=0
            )

    def test_invalid_duration(self):
        with self.assertRaises(ValueError):
            decode_bounded(
                self.path, max_duration=0
            )

    def test_normalized_samples(self):
        self.create_audio(1)

        audio = decode_bounded(self.path)

        self.assertLessEqual(
            float(np.max(np.abs(audio))), 1.0
        )


class TranscriptionPolicyTests(unittest.TestCase):

    def test_current_profile(self):
        options = transcription_options("current")

        self.assertEqual(options["beam_size"], 5)
        self.assertNotIn("initial_prompt", options)

    def test_technical_profile(self):
        options = transcription_options(
            "technical_context"
        )

        self.assertIn(
            "PostgreSQL", options["initial_prompt"]
        )

    def test_vad_retained(self):
        self.assertTrue(
            transcription_options(
                "technical_context"
            )["vad_filter"]
        )

    def test_previous_text_disabled(self):
        self.assertFalse(
            transcription_options(
                "technical_context"
            )["condition_on_previous_text"]
        )

    def test_invalid_profile(self):
        with self.assertRaises(ValueError):
            transcription_options("unknown")

    def test_environment_configuration(self):
        with patch.dict(
            "os.environ",
            {"WHISPER_PROFILE": "technical_context"}
        ):
            self.assertIn(
                "initial_prompt",
                transcription_options()
            )


if __name__ == "__main__":
    unittest.main()
