import json
import re
import time
import tempfile
import statistics
from pathlib import Path
from urllib.request import Request, urlopen

from faster_whisper import WhisperModel

SAMPLES = [
    "Python is a high level programming language.",
    "A database transaction should be atomic.",
    "REST APIs use HTTP methods to exchange data.",
    "Encapsulation combines data and methods.",
    "PostgreSQL supports relational database queries.",
    "FastAPI supports asynchronous request handling.",
    "JWT tokens are used for authentication.",
    "SQL joins combine rows from multiple tables.",
    "React components can manage local state.",
    "Object oriented programming supports inheritance.",
]

PROFILES = {
    "current": {
        "beam_size": 5,
        "vad_filter": True,
        "condition_on_previous_text": False,
    },
    "fast": {
        "beam_size": 1,
        "vad_filter": True,
        "condition_on_previous_text": False,
    },
    "balanced": {
        "beam_size": 3,
        "vad_filter": True,
        "condition_on_previous_text": False,
    },
    "technical_context": {
        "beam_size": 5,
        "vad_filter": True,
        "condition_on_previous_text": False,
        "initial_prompt": (
            "Technical software engineering interview. "
            "Python, PostgreSQL, SQL, REST APIs, HTTP, "
            "FastAPI, JWT, React, TypeScript, Git, "
            "encapsulation and inheritance."
        ),
    },
    "without_vad": {
        "beam_size": 5,
        "vad_filter": False,
        "condition_on_previous_text": False,
    },
}


def normalize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def word_error_rate(reference, hypothesis):
    ref = normalize(reference)
    hyp = normalize(hypothesis)

    previous = list(range(len(hyp) + 1))

    for i, expected in enumerate(ref, 1):
        current = [i]

        for j, actual in enumerate(hyp, 1):
            current.append(min(
                current[j - 1] + 1,
                previous[j] + 1,
                previous[j - 1] + (expected != actual),
            ))

        previous = current

    return previous[-1] / max(len(ref), 1)


def synthesize(text):
    request = Request(
        "http://127.0.0.1:8001/synthesize",
        data=json.dumps({"text": text}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    with urlopen(request, timeout=60) as response:
        return response.read()


def main():
    print("===== WHISPER PROFILE BENCHMARK =====")

    with tempfile.TemporaryDirectory() as directory:
        samples = []

        print("Generating fixed audio samples...")

        for index, text in enumerate(SAMPLES):
            path = Path(directory) / f"sample-{index}.wav"
            path.write_bytes(synthesize(text))
            samples.append((text, path))

        print("Loading existing Whisper model...")

        model = WhisperModel(
            "base.en",
            device="cpu",
            compute_type="int8",
            local_files_only=True,
        )

        results = []

        for name, options in PROFILES.items():
            print(f"\n===== PROFILE: {name} =====")

            errors = []
            timings = []

            # Warm up each configuration.
            segments, _ = model.transcribe(
                str(samples[0][1]),
                language="en",
                **options,
            )
            list(segments)

            for reference, path in samples:
                start = time.perf_counter()

                segments, _ = model.transcribe(
                    str(path),
                    language="en",
                    **options,
                )

                transcript = " ".join(
                    segment.text.strip()
                    for segment in segments
                ).strip()

                elapsed = time.perf_counter() - start
                wer = word_error_rate(reference, transcript)

                errors.append(wer)
                timings.append(elapsed)

                print("Reference:", reference)
                print("Transcript:", transcript)
                print(
                    f"WER: {wer * 100:.2f}% | "
                    f"Latency: {elapsed:.3f}s"
                )
                print()

            results.append({
                "profile": name,
                "samples": len(errors),
                "mean_wer_percent": round(
                    statistics.mean(errors) * 100, 2
                ),
                "mean_latency_seconds": round(
                    statistics.mean(timings), 3
                ),
                "median_latency_seconds": round(
                    statistics.median(timings), 3
                ),
            })

        print("\n===== PROFILE COMPARISON =====")

        for result in sorted(
            results,
            key=lambda r: (
                r["mean_wer_percent"],
                r["mean_latency_seconds"],
            ),
        ):
            print(json.dumps(result))

        print("\nBENCHMARK COMPLETED")


if __name__ == "__main__":
    main()
