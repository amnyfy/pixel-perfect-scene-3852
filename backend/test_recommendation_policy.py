from recommendation_policy import (
    learning_action,
    recommend,
    build_recommendations,
)

passed = 0


def check(label, condition):
    global passed

    assert condition, f"FAIL: {label}"

    passed += 1
    print(f"PASS: {label}")


check(
    "Python recommendation available",
    "Python" in learning_action("Python")
)

check(
    "Skill alias supported",
    learning_action("Python programming")
    == learning_action("Python")
)

check(
    "Unknown skill supported",
    "Kubernetes" in learning_action("Kubernetes")
)

check(
    "Unanswered response handled",
    "No substantive answer" in recommend(
        "Python", 0, "I don't know."
    )
)

check(
    "Weak answer receives revision guidance",
    "Prioritize revision" in recommend(
        "SQL", 25, "SQL stores data."
    )
)

check(
    "Partial answer receives learning guidance",
    "Strengthen" in recommend(
        "FastAPI", 55, "FastAPI creates APIs."
    )
)

check(
    "Good answer receives refinement guidance",
    "Refine" in recommend(
        "Python", 75, "Sample answer."
    )
)

check(
    "Strong answer needs no automatic recommendation",
    recommend("Python", 95, "Strong answer.") is None
)

assessments = [
    {
        "topic": "Python",
        "score": 90,
        "answer": "Strong answer."
    },
    {
        "topic": "FastAPI",
        "score": 60,
        "answer": "Partial answer."
    },
    {
        "topic": "PostgreSQL",
        "score": 20,
        "answer": "Weak answer."
    },
    {
        "topic": "PostgreSQL",
        "score": 30,
        "answer": "Another answer."
    },
]

results = build_recommendations(assessments)

check(
    "Weakest skill prioritized",
    results[0].startswith("PostgreSQL:")
)

check(
    "Duplicate recommendations prevented",
    len(results) == 2
)

check(
    "Recommendation limit respected",
    len(build_recommendations(
        assessments, limit=1
    )) == 1
)

check(
    "Empty assessment handled",
    build_recommendations([]) == []
)

print(f"\nPASSED: {passed}/12")
print("ALL RECOMMENDATION POLICY TESTS PASSED")
