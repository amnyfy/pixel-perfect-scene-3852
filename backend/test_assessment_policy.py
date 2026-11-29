from assessment_policy import get_assessment_rubric

passed = 0


def check(label, condition):
    global passed

    assert condition, f"FAIL: {label}"

    passed += 1
    print(f"PASS: {label}")


for interview_type in [
    "Technical",
    "HR",
    "Behavioral",
]:
    rubric = get_assessment_rubric(
        interview_type, 0
    )

    check(
        f"{interview_type} category selected",
        rubric["category"] == interview_type
    )

    check(
        f"{interview_type} total marks equal 100",
        sum(rubric["maximum_marks"].values()) == 100
    )

expected = [
    "Technical",
    "Technical",
    "Behavioral",
    "Technical",
    "HR",
]

for index, category in enumerate(expected):
    rubric = get_assessment_rubric(
        "Mixed", index
    )

    check(
        f"Mixed question {index + 1}: {category}",
        rubric["category"] == category
    )

check(
    "Technical and HR criteria differ",
    get_assessment_rubric("Technical", 0)["criteria"]
    != get_assessment_rubric("HR", 0)["criteria"]
)

check(
    "Behavioral rubric includes structured examples",
    "situation" in get_assessment_rubric(
        "Behavioral", 0
    )["criteria"]["depth"].lower()
)

print(f"\nPASSED: {passed}/13")
print("ALL ASSESSMENT POLICY TESTS PASSED")
