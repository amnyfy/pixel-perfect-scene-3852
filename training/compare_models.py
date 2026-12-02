import argparse
import json
import math

from pathlib import Path


def compare(baseline, candidate):

    comparable_fields = [
        "benchmark_version",
        "benchmark_sha256",
        "system_prompt",
        "generation_options",
        "ollama_version",
    ]

    for field in comparable_fields:

        if baseline[field] != candidate[field]:
            raise ValueError(
                f"Incompatible benchmark field: {field}"
            )

    if (
        baseline["model_digest"]
        == candidate["model_digest"]
    ):
        raise ValueError(
            "Candidate and baseline are identical."
        )

    old = baseline["summary"]
    new = candidate["summary"]

    if old["total"] != new["total"]:
        raise ValueError("Different benchmark sizes.")

    if new["total"] < 25:
        raise ValueError("Insufficient benchmark cases.")

    rate_fields = [
        "request_success_rate",
        "format_valid_rate",
        "topic_match_rate",
        "duplicate_rate",
        "screening_pass_rate",
    ]

    for summary in (old, new):

        for field in rate_fields:

            value = summary[field]

            if (
                not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not 0 <= value <= 100
            ):
                raise ValueError("Invalid metric.")

    old_latency = old["mean_latency_seconds"]
    new_latency = new["mean_latency_seconds"]

    latency_valid = (
        isinstance(old_latency, (int, float))
        and isinstance(new_latency, (int, float))
        and math.isfinite(old_latency)
        and math.isfinite(new_latency)
        and old_latency > 0
        and new_latency > 0
    )

    improvement = round(
        new["screening_pass_rate"]
        - old["screening_pass_rate"],
        2,
    )

    gates = {
        "request_reliability":
            new["request_success_rate"] == 100,

        "format_quality":
            new["format_valid_rate"] >= 96,

        "topic_relevance":
            new["topic_match_rate"] >= 92,

        "duplicate_control":
            new["duplicate_rate"] <= 4,

        "overall_quality":
            new["screening_pass_rate"] >= 92,

        "minimum_improvement":
            improvement >= 4,

        "no_format_regression":
            new["format_valid_rate"]
            >= old["format_valid_rate"],

        "no_relevance_regression":
            new["topic_match_rate"]
            >= old["topic_match_rate"],

        "latency_budget":
            latency_valid
            and new_latency <= old_latency * 1.25,
    }

    return {
        "gates": gates,
        "screening_improvement_points": improvement,
        "screening_passed": all(gates.values()),
        "independent_review_required": True,
        "deployment_approved": False,
    }


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--baseline", required=True)
    parser.add_argument("--candidate", required=True)

    args = parser.parse_args()

    baseline = json.loads(
        Path(args.baseline).read_text()
    )

    candidate = json.loads(
        Path(args.candidate).read_text()
    )

    result = compare(baseline, candidate)

    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
