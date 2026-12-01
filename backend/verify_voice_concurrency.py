import time
import statistics
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import httpx


BASE_URL = "http://127.0.0.1:8001"


def synthesize(text):
    response = httpx.post(
        f"{BASE_URL}/synthesize",
        json={"text": text},
        timeout=60,
    )
    response.raise_for_status()
    return response.content


def transcribe(audio, barrier=None):
    if barrier is not None:
        barrier.wait(timeout=20)

    start = time.perf_counter()

    response = httpx.post(
        f"{BASE_URL}/transcribe",
        files={
            "file": (
                "sample.wav",
                audio,
                "audio/wav",
            )
        },
        timeout=180,
    )

    elapsed = time.perf_counter() - start

    try:
        payload = response.json()
    except ValueError:
        payload = {}

    return {
        "status": response.status_code,
        "latency": round(elapsed, 3),
        "transcript": payload.get("transcript"),
        "detail": payload.get("detail"),
        "retry_after": response.headers.get(
            "Retry-After"
        ),
    }


def run_batch(audio, workers):
    barrier = threading.Barrier(workers)

    with ThreadPoolExecutor(
        max_workers=workers
    ) as executor:

        futures = [
            executor.submit(
                transcribe, audio, barrier
            )
            for _ in range(workers)
        ]

        results = [
            future.result()
            for future in futures
        ]

    counts = Counter(
        result["status"]
        for result in results
    )

    for result in results:
        print(result)

    print("Status distribution:", dict(counts))

    print(
        "Mean latency:",
        round(statistics.mean(
            r["latency"] for r in results
        ), 3),
    )

    assert all(
        r["status"] in (200, 503)
        for r in results
    ), "Unexpected response status"

    assert counts[200] >= 1, (
        "No successful transcription"
    )

    for result in results:
        if result["status"] == 200:
            assert result["transcript"]

        if result["status"] == 503:
            assert result["retry_after"]

    return counts


def main():
    print("===== AUDIO CONCURRENCY TEST =====")

    audio = synthesize(
        "Python supports object oriented programming. "
        "Database transactions provide atomicity. "
        "REST APIs use HTTP methods. "
        "PostgreSQL supports relational queries. "
        "FastAPI supports asynchronous applications."
    )

    rejected = 0

    for workers in (1, 2, 4, 8):
        print(
            f"\n===== {workers} CONCURRENT REQUESTS ====="
        )

        counts = run_batch(audio, workers)
        rejected += counts[503]

        time.sleep(1)

    print("\n===== OVERLOAD RECOVERY =====")

    result = transcribe(audio)
    print(result)

    assert result["status"] == 200
    assert result["transcript"]

    print("\n===== FINAL HEALTH =====")

    health = httpx.get(
        f"{BASE_URL}/health",
        timeout=10,
    )

    health.raise_for_status()

    assert health.json()["model_loaded"]
    assert health.json()["tts_loaded"]

    print(health.json())

    if rejected:
        print("PASS: Overload rejection observed")
    else:
        print(
            "INCONCLUSIVE: Overload rejection "
            "was not triggered"
        )

    print("PASS: Audio service recovered")
    print("CONCURRENCY TEST COMPLETED")


if __name__ == "__main__":
    main()
