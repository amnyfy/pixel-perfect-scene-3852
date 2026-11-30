import io
import re
import time
import wave
import statistics

import httpx

BASE = "http://127.0.0.1:8001"

SENTENCES = [
    "Python is a high level programming language.",
    "A database transaction should be atomic.",
    "REST APIs use HTTP methods to exchange data.",
    "Encapsulation combines data and methods.",
    "PostgreSQL supports relational database queries.",
]


def normalize(value):
    return re.findall(
        r"[a-z0-9]+",
        value.lower()
    )


def word_error_rate(reference, hypothesis):
    a = normalize(reference)
    b = normalize(hypothesis)

    previous = list(range(len(b) + 1))

    for i, word in enumerate(a, 1):
        current = [i]

        for j, other in enumerate(b, 1):
            current.append(min(
                current[-1] + 1,
                previous[j] + 1,
                previous[j - 1] + (
                    word != other
                ),
            ))

        previous = current

    return previous[-1] / max(1, len(a))


tts_times = []
stt_times = []
error_rates = []
completed = 0

with httpx.Client(timeout=180) as client:

    health = client.get(BASE + "/health")
    health.raise_for_status()

    print("Audio health:", health.json())

    for index, sentence in enumerate(
        SENTENCES, 1
    ):
        print(f"\n===== SAMPLE {index} =====")

        try:
            start = time.perf_counter()

            response = client.post(
                BASE + "/synthesize",
                json={"text": sentence},
            )

            response.raise_for_status()

            tts_elapsed = (
                time.perf_counter() - start
            )

            audio = response.content

            with wave.open(
                io.BytesIO(audio), "rb"
            ) as wav:
                duration = (
                    wav.getnframes()
                    / wav.getframerate()
                )

                sample_rate = wav.getframerate()

            start = time.perf_counter()

            response = client.post(
                BASE + "/transcribe",
                files={
                    "file": (
                        "benchmark.wav",
                        audio,
                        "audio/wav",
                    )
                },
            )

            response.raise_for_status()

            stt_elapsed = (
                time.perf_counter() - start
            )

            result = response.json()

            transcript = (
                result.get("transcript")
                or result.get("text")
                or ""
            )

            wer = word_error_rate(
                sentence, transcript
            )

            print("Reference:", sentence)
            print("Transcript:", transcript)
            print("Sample rate:", sample_rate)
            print("Audio bytes:", len(audio))
            print("Audio duration:", round(duration, 3))
            print("TTS seconds:", round(tts_elapsed, 3))
            print("STT seconds:", round(stt_elapsed, 3))
            print("Word error rate:", round(wer * 100, 2), "%")

            print(
                "STT real-time factor:",
                round(
                    stt_elapsed / max(duration, 0.001),
                    3,
                ),
            )

            tts_times.append(tts_elapsed)
            stt_times.append(stt_elapsed)
            error_rates.append(wer)

            completed += 1

        except Exception as exc:
            print(
                "REVIEW:",
                type(exc).__name__,
                str(exc),
            )

print("\n===== BENCHMARK SUMMARY =====")

print("Completed:", completed, "/", len(SENTENCES))

if completed:
    print(
        "Average TTS seconds:",
        round(statistics.mean(tts_times), 3),
    )

    print(
        "Average STT seconds:",
        round(statistics.mean(stt_times), 3),
    )

    print(
        "Average word error rate:",
        round(
            statistics.mean(error_rates) * 100,
            2,
        ),
        "%",
    )

raise SystemExit(
    0 if completed == len(SENTENCES) else 1
)
