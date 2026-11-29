from scoring_policy import (
    is_unanswered,
    validate_marks,
    calculate_question_score,
    calculate_final_score,
)

passed = 0


def check(label, condition):
    global passed

    assert condition, f"FAIL: {label}"

    passed += 1
    print(f"PASS: {label}")


def rejects(label, action):
    try:
        action()
    except ValueError:
        check(label, True)
    else:
        check(label, False)


perfect = {
    "correctness": 40,
    "depth": 25,
    "relevance": 20,
    "clarity": 15,
}

partial = {
    "correctness": 20,
    "depth": 10,
    "relevance": 15,
    "clarity": 10,
}

for answer in [
    "",
    "I don't know.",
    "I don’t know.",
    "IDK",
    "Skip",
    "No idea",
    "Not sure.",
]:
    check(
        f"Unanswered detected: {answer!r}",
        is_unanswered(answer)
    )

check(
    "Substantive answer preserved",
    not is_unanswered(
        "I am not sure, but Python supports inheritance."
    )
)

check(
    "Short correct answer preserved",
    not is_unanswered("A primary key is unique.")
)

check(
    "Perfect marks produce 100",
    calculate_question_score(
        perfect, "Valid answer"
    ) == 100
)

check(
    "Partial marks produce 55",
    calculate_question_score(
        partial, "Valid answer"
    ) == 55
)

check(
    "Unanswered question overrides model marks",
    calculate_question_score(
        perfect, "I don't know."
    ) == 0
)

rejects(
    "Excessive correctness marks rejected",
    lambda: validate_marks({
        **perfect,
        "correctness": 41
    })
)

rejects(
    "Negative marks rejected",
    lambda: validate_marks({
        **perfect,
        "depth": -1
    })
)

rejects(
    "Boolean marks rejected",
    lambda: validate_marks({
        **perfect,
        "clarity": True
    })
)

rejects(
    "Missing criteria rejected",
    lambda: validate_marks({
        "correctness": 40
    })
)

check(
    "All unanswered questions produce zero",
    calculate_final_score([0, 0, 0, 0, 0]) == 0
)

check(
    "All perfect answers produce 100",
    calculate_final_score(
        [100, 100, 100, 100, 100]
    ) == 100
)

check(
    "Mixed performance average calculated",
    calculate_final_score(
        [80, 60, 40, 100, 20]
    ) == 60
)

check(
    "Skipped questions included in average",
    calculate_final_score(
        [100, 100, 0, 0, 0]
    ) == 40
)

check(
    "Consistent rounding",
    calculate_final_score([80, 81]) == 81
)

rejects(
    "Invalid final score rejected",
    lambda: calculate_final_score([101, 80])
)

print(f"\nPASSED: {passed}/22")
print("ALL SCORING POLICY TESTS PASSED")
