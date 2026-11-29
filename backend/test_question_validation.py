from question_quality import (
    technical_skills,
    specific_fallback,
    valid_question,
    QUESTION_BANK,
)

passed = 0


def check(label, condition):
    global passed

    assert condition, f"FAIL: {label}"

    passed += 1
    print(f"PASS: {label}")


check(
    "Soft skills removed from technical interview",
    technical_skills([
        "Python",
        "teamwork",
        "SQL",
        "communication",
    ]) == ["Python", "SQL"]
)

check(
    "Unknown technical skill preserved",
    technical_skills(["Kubernetes"]) == ["Kubernetes"]
)

check(
    "Python alias supported",
    specific_fallback(
        "Python programming", "Beginner"
    ) == specific_fallback(
        "Python", "Beginner"
    )
)

check(
    "Unknown skill uses generic fallback",
    specific_fallback(
        "Unknown technology", "Intermediate"
    ) is None
)

check(
    "Empty question rejected",
    not valid_question("")
)

check(
    "Multiple questions rejected",
    not valid_question(
        "What is Python? What is Java?"
    )
)

check(
    "Answer explanation rejected",
    not valid_question(
        "Answer: Python is a programming language."
    )
)

check(
    "Oversized question rejected",
    not valid_question("x" * 401)
)

check(
    "Valid technical question accepted",
    valid_question(
        "How would you handle exceptions in Python?"
    )
)

for topic, levels in QUESTION_BANK.items():
    for difficulty, question in levels.items():
        check(
            f"{topic} - {difficulty}",
            valid_question(question)
        )

print(f"\nPASSED: {passed}")
print("ALL QUESTION VALIDATION TESTS PASSED")
