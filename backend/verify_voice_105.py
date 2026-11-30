import io
import wave
import unittest

import httpx


BASE = "http://127.0.0.1:8001"


def silence_wav(seconds):
    output = io.BytesIO()

    with wave.open(output, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)

        wav.writeframes(
            b"\x00\x00" * int(seconds * 16000)
        )

    return output.getvalue()


class LiveAudioTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = httpx.Client(timeout=180)

    @classmethod
    def tearDownClass(cls):
        cls.client.close()

    def transcribe(self, name, data):
        return self.client.post(
            BASE + "/transcribe",
            files={
                "file": (
                    name,
                    data,
                    "application/octet-stream",
                )
            },
        )

    def test_health(self):
        response = self.client.get(BASE + "/health")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()["model_loaded"])
        self.assertTrue(response.json()["tts_loaded"])

    def test_empty_file(self):
        response = self.transcribe(
            "empty.wav", b""
        )

        self.assertEqual(response.status_code, 400)

    def test_unsupported_format(self):
        response = self.transcribe(
            "sample.txt", b"not audio"
        )

        self.assertEqual(response.status_code, 415)

    def test_corrupted_audio(self):
        response = self.transcribe(
            "corrupted.wav", b"invalid wave data"
        )

        self.assertEqual(response.status_code, 422)

    def test_silent_audio(self):
        response = self.transcribe(
            "silence.wav", silence_wav(3)
        )

        self.assertEqual(response.status_code, 422)

    def test_short_audio(self):
        response = self.transcribe(
            "short.wav", silence_wav(0.1)
        )

        self.assertEqual(response.status_code, 422)

    def test_excessive_duration(self):
        response = self.transcribe(
            "long.wav", silence_wav(121)
        )

        self.assertEqual(response.status_code, 422)

    def test_excessive_size(self):
        response = self.transcribe(
            "large.wav",
            b"\x00" * (10 * 1024 * 1024 + 1),
        )

        self.assertEqual(response.status_code, 413)

    def test_real_speech_pipeline(self):
        sentence = (
            "Python is a programming language."
        )

        speech = self.client.post(
            BASE + "/synthesize",
            json={"text": sentence},
        )

        self.assertEqual(speech.status_code, 200)

        self.assertIn(
            "audio/wav",
            speech.headers.get("content-type", ""),
        )

        response = self.transcribe(
            "speech.wav", speech.content
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertIn(
            "python",
            data["transcript"].lower(),
        )

        self.assertIn("audio_quality", data)

        quality = data["audio_quality"]

        self.assertGreater(quality["peak"], 0)
        self.assertGreater(data["duration"], 0)

        print("Transcript:", data["transcript"])
        print("Audio quality:", quality)


if __name__ == "__main__":
    unittest.main(verbosity=2)
