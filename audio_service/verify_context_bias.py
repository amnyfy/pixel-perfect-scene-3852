import tempfile
import statistics
from pathlib import Path

import json
from urllib.request import Request, urlopen

from faster_whisper import WhisperModel

from benchmark_whisper_profiles import (
    word_error_rate,
)

from transcription_policy import (
    transcription_options,
)


SAMPLES = [
    (
        "HR",
        "I enjoy working with people "
        "and learning new things."
    ),
    (
        "HR",
        "My greatest strength is patience "
        "and clear communication."
    ),
    (
        "Behavioral",
        "I helped my team resolve a disagreement."
    ),
    (
        "Behavioral",
        "We completed the project before the deadline."
    ),
    (
        "Unknown",
        "I do not know the answer to this question."
    ),
    (
        "Unknown",
        "I am not familiar with that topic."
    ),
    (
        "Incorrect",
        "Python is a type of database."
    ),
    (
        "Incorrect",
        "SQL is used only for designing images."
    ),
    (
        "Technical",
        "Database transactions should be atomic."
    ),
    (
        "Technical",
        "PostgreSQL supports relational queries."
    ),
    (
        "Unrelated",
        "The weather is pleasant today."
    ),
    (
        "Unrelated",
        "I travelled to college by train."
    ),
]


def main():
    print("===== CONTEXT BIAS BENCHMARK =====")

    model = WhisperModel(
        "base.en",
        device="cpu",
        compute_type="int8",
        local_files_only=True,
    )

    results = {
        "current": [],
        "technical_context": [],
    }

    with tempfile.TemporaryDirectory() as directory:

        for index, (category, reference) in enumerate(
            SAMPLES, 1
        ):
            request = Request(
                "http://127.0.0.1:8001/synthesize",
                data=json.dumps({"text": reference}).encode(),
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            with urlopen(request, timeout=60) as response:
                audio = response.read()

            path = Path(directory) / f"{index}.wav"
            path.write_bytes(audio)

            print(f"\n===== SAMPLE {index} =====")
            print("Category:", category)
            print("Reference:", reference)

            for profile in results:
                segments, _ = model.transcribe(
                    str(path),
                    **transcription_options(profile),
                )

                transcript = " ".join(
                    segment.text.strip()
                    for segment in segments
                ).strip()

                wer = word_error_rate(
                    reference, transcript
                )

                results[profile].append(
                    (category, wer)
                )

                print(profile, ":", transcript)
                print(
                    "WER:",
                    round(wer * 100, 2),
                    "%"
                )

    print("\n===== SUMMARY =====")

    for profile, rows in results.items():

        print("Profile:", profile)

        print(
            "Overall mean WER:",
            round(statistics.mean(
                wer for _, wer in rows
            ) * 100, 2),
        )

        for category in sorted(
            {category for category, _ in rows}
        ):
            values = [
                wer for name, wer in rows
                if name == category
            ]

            print(
                category,
                round(
                    statistics.mean(values) * 100,
                    2
                ),
                "%"
            )

    print("\nCONTEXT BIAS BENCHMARK COMPLETED")


if __name__ == "__main__":
    main()
