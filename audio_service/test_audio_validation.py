import unittest

import numpy as np

from audio_validation import (
    inspect_audio,
    AudioValidationError,
)


class AudioValidationTests(unittest.TestCase):

    def test_empty_audio(self):
        with self.assertRaises(AudioValidationError):
            inspect_audio(np.array([]))

    def test_silent_audio(self):
        with self.assertRaises(AudioValidationError):
            inspect_audio(np.zeros(16000))

    def test_extremely_quiet_audio(self):
        with self.assertRaises(AudioValidationError):
            inspect_audio(
                np.full(16000, 0.000001)
            )

    def test_nan_audio(self):
        samples = np.ones(16000) * 0.1
        samples[0] = np.nan

        with self.assertRaises(AudioValidationError):
            inspect_audio(samples)

    def test_infinite_audio(self):
        samples = np.ones(16000) * 0.1
        samples[0] = np.inf

        with self.assertRaises(AudioValidationError):
            inspect_audio(samples)

    def test_short_audio(self):
        with self.assertRaises(AudioValidationError):
            inspect_audio(np.ones(100) * 0.1)

    def test_long_audio(self):
        with self.assertRaises(AudioValidationError):
            inspect_audio(
                np.ones(121 * 16000) * 0.1
            )

    def test_invalid_channels(self):
        with self.assertRaises(AudioValidationError):
            inspect_audio(
                np.ones((16000, 2)) * 0.1
            )

    def test_valid_signal(self):
        samples = 0.2 * np.sin(
            2 * np.pi * 440 *
            np.arange(16000) / 16000
        )

        result = inspect_audio(samples)

        self.assertEqual(result.duration, 1.0)
        self.assertAlmostEqual(result.peak, 0.2)
        self.assertEqual(result.clipping_ratio, 0)

    def test_soft_signal(self):
        samples = 0.001 * np.sin(
            2 * np.pi * 440 *
            np.arange(16000) / 16000
        )

        result = inspect_audio(samples)

        self.assertLess(result.rms_dbfs, -50)

    def test_clipping_measurement(self):
        result = inspect_audio(
            np.ones(16000)
        )

        self.assertEqual(
            result.clipping_ratio, 1.0
        )

    def test_duration_boundary(self):
        result = inspect_audio(
            np.ones(4800) * 0.1
        )

        self.assertEqual(result.duration, 0.3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
