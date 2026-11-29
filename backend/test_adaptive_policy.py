from types import SimpleNamespace

from adaptive_policy import (
    is_unknown_answer,
    effective_difficulty,
    can_follow_up,
)

passed = 0


def check(label, condition):
    global passed

    assert condition, f"FAIL: {label}"

    passed += 1
    print(f"PASS: {label}")


check(
    "Unknown answer recognized",
    is_unknown_answer("I don't know.")
)

check(
    "Normal answer not classified as unknown",
    not is_unknown_answer("Python supports OOP.")
)

check(
    "Weak intermediate answer reduces difficulty",
    effective_difficulty(
        "Intermediate", "weak"
    ) == "Beginner"
)

check(
    "Strong intermediate answer increases difficulty",
    effective_difficulty(
        "Intermediate", "strong"
    ) == "Advanced"
)

check(
    "Beginner difficulty remains bounded",
    effective_difficulty(
        "Beginner", "strong"
    ) == "Beginner"
)

check(
    "Advanced difficulty remains bounded",
    effective_difficulty(
        "Advanced", "strong"
    ) == "Advanced"
)

history = [
    SimpleNamespace(
        question="[Python] Explain inheritance.",
        answer="Inheritance allows code reuse."
    )
]

check(
    "Partial technical answer permits follow-up",
    can_follow_up(
        history, "Technical", "Technical", "partial"
    )
)

check(
    "Unknown answer moves to another topic",
    not can_follow_up(
        history, "Technical", "Technical", "unknown"
    )
)

check(
    "Mixed interview category preserved",
    not can_follow_up(
        history, "Behavioral", "Technical", "partial"
    )
)

history.append(
    SimpleNamespace(
        question="[Python] Explain multiple inheritance.",
        answer="A class can have multiple parents."
    )
)

check(
    "Repeated follow-up prevented",
    not can_follow_up(
        history, "Technical", "Technical", "partial"
    )
)

print(f"\nPASSED: {passed}/10")
print("ALL ADAPTIVE POLICY TESTS PASSED")
