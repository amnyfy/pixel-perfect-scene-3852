from collections import Counter

from dataset_quality import evaluate_example


MAX_EXAMPLES_PER_ACCOUNT = 25
MAX_EXAMPLES_PER_INTERVIEW = 5
MAX_IDENTICAL_ANSWERS = 3
MAX_BATCH_SIZE = 1000


def screen_batch(examples):

    accepted = []
    rejected = []

    fingerprints = set()

    account_counts = Counter()
    interview_counts = Counter()
    answer_counts = Counter()

    if len(examples) > MAX_BATCH_SIZE:
        raise ValueError("Dataset batch exceeds limit.")

    for example in examples:

        decision = evaluate_example(
            example.question,
            example.answer,
            example.category,
            fingerprints,
        )

        reasons = list(decision.reasons)

        answer_key = " ".join(
            example.answer.casefold().split()
        )

        if (
            account_counts[example.user_id]
            >= MAX_EXAMPLES_PER_ACCOUNT
        ):
            reasons.append("account_contribution_limit")

        if (
            interview_counts[example.interview_id]
            >= MAX_EXAMPLES_PER_INTERVIEW
        ):
            reasons.append("interview_contribution_limit")

        if (
            answer_counts[answer_key]
            >= MAX_IDENTICAL_ANSWERS
        ):
            reasons.append("repeated_answer_limit")

        if reasons:
            rejected.append({
                "example_id": example.id,
                "reasons": sorted(set(reasons)),
            })
            continue

        fingerprints.add(decision.fingerprint)

        account_counts[example.user_id] += 1
        interview_counts[example.interview_id] += 1
        answer_counts[answer_key] += 1

        accepted.append(example.id)

    return {
        "screened": accepted,
        "rejected": rejected,
        "total": len(examples),
        "training_approved": 0,
    }
