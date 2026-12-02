import argparse
import hashlib
import json
import time

from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from training.evaluation_metrics import (
    evaluate_question,
    summarize,
)


BENCHMARK_VERSION = "1.0"

OLLAMA_URL = "http://127.0.0.1:11434"

SYSTEM_PROMPT = (
    "You are a professional interview question "
    "generator. Generate exactly one interview "
    "question matching the requested topic, "
    "category and difficulty. Return only the "
    "question without an answer, label or explanation."
)

OPTIONS = {
    "temperature": 0.1,
    "seed": 42,
    "num_ctx": 2048,
    "num_predict": 128,
}


def request_json(path, payload=None):

    request = Request(
        OLLAMA_URL + path,
        data=(
            json.dumps(payload).encode("utf-8")
            if payload is not None else None
        ),
        headers={
            "Content-Type": "application/json"
        },
    )

    with urlopen(request, timeout=120) as response:
        return json.loads(response.read())


def get_model_digest(model):

    response = request_json("/api/tags")

    for item in response.get("models", []):

        if item.get("name") == model:

            digest = item.get("digest")

            if not digest:
                raise RuntimeError(
                    "Model digest unavailable."
                )

            return digest

    raise RuntimeError("Requested model not installed.")


def generate(model, case):

    prompt = (
        f"Category: {case['category']}\n"
        f"Difficulty: {case['difficulty']}\n"
        f"Topic: {case['topic']}\n"
        "Generate one interview question."
    )

    response = request_json(
        "/api/chat",
        {
            "model": model,
            "stream": False,
            "messages": [
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": prompt,
                },
            ],
            "options": OPTIONS,
            "keep_alive": "5m",
        },
    )

    return response["message"]["content"].strip()


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--model", required=True)
    parser.add_argument("--benchmark", required=True)
    parser.add_argument("--output", required=True)

    args = parser.parse_args()

    benchmark_bytes = Path(
        args.benchmark
    ).read_bytes()

    cases = json.loads(benchmark_bytes)

    if not isinstance(cases, list) or not cases:
        raise ValueError("Invalid benchmark.")

    ids = [case["id"] for case in cases]

    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate benchmark IDs.")

    output = Path(args.output)

    if output.exists():
        raise RuntimeError(
            "Benchmark output already exists."
        )

    model_digest = get_model_digest(args.model)

    version = request_json("/api/version")

    print("Model:", args.model)
    print("Model digest:", model_digest)
    print("Benchmark cases:", len(cases))

    # Warm-up excluded from measured latency.
    generate(args.model, cases[0])

    results = []
    previous = []

    for case in cases:

        started = time.perf_counter()

        try:

            question = generate(args.model, case)

            latency = time.perf_counter() - started

            metrics = evaluate_question(
                case,
                question,
                previous,
            )

            result = {
                "id": case["id"],
                "category": case["category"],
                "difficulty": case["difficulty"],
                "topic": case["topic"],
                "question": question,
                "request_ok": True,
                "latency_seconds": round(latency, 4),
                **metrics,
            }

            if metrics["format_valid"]:
                previous.append(question)

        except Exception as exc:

            result = {
                "id": case["id"],
                "category": case["category"],
                "difficulty": case["difficulty"],
                "topic": case["topic"],
                "question": None,
                "request_ok": False,
                "error_type": type(exc).__name__,
                "latency_seconds": round(
                    time.perf_counter() - started, 4
                ),
                "format_valid": False,
                "topic_match": False,
                "duplicate": False,
                "screening_passed": False,
            }

        results.append(result)

        print(
            case["id"],
            "PASS" if result["screening_passed"]
            else "FAIL",
            result["latency_seconds"],
            "seconds",
            flush=True,
        )

    if get_model_digest(args.model) != model_digest:
        raise RuntimeError(
            "Model changed during benchmark."
        )

    report = {
        "benchmark_version": BENCHMARK_VERSION,
        "benchmark_sha256": hashlib.sha256(
            benchmark_bytes
        ).hexdigest(),
        "model": args.model,
        "model_digest": model_digest,
        "ollama_version": version,
        "system_prompt": SYSTEM_PROMPT,
        "generation_options": OPTIONS,
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "summary": summarize(results),
        "results": results,
        "deployment_approved": False,
    }

    output.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with output.open("x") as handle:
        json.dump(report, handle, indent=2)

    print(json.dumps(report["summary"], indent=2))
    print("Report saved:", output)
    print("Deployment approved: False")


if __name__ == "__main__":
    main()
