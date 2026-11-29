from evidence_policy import (
    EvidenceClaim,
    evidence_exists,
    verify_claims,
)

passed = 0


def check(label, condition):
    global passed

    assert condition, f"FAIL: {label}"

    passed += 1
    print(f"PASS: {label}")


answer = (
    "Python dictionaries store information "
    "using key-value pairs."
)

check(
    "Exact evidence accepted",
    evidence_exists(answer, "key-value pairs")
)

check(
    "Case-insensitive evidence accepted",
    evidence_exists(answer, "KEY-VALUE PAIRS")
)

check(
    "Whitespace normalized",
    evidence_exists(answer, "using   key-value pairs")
)

check(
    "Invented evidence rejected",
    not evidence_exists(answer, "memory optimization")
)

check(
    "Empty evidence rejected",
    not evidence_exists(answer, "")
)

check(
    "Whitespace-only evidence rejected",
    not evidence_exists(answer, "   ")
)

check(
    "Empty answer cannot support evidence",
    not evidence_exists("", "Python")
)

check(
    "Unicode apostrophe normalized",
    evidence_exists(
        "I don’t know.",
        "I don't know."
    )
)

claims = [
    EvidenceClaim(
        feedback="Understands dictionary structure.",
        evidence="key-value pairs"
    ),
    EvidenceClaim(
        feedback="Understands memory optimization.",
        evidence="memory optimization"
    ),
]

accepted, rejected = verify_claims(answer, claims)

check(
    "Supported claim retained",
    len(accepted) == 1
)

check(
    "Unsupported claim rejected",
    len(rejected) == 1
)

check(
    "Original feedback preserved",
    accepted[0].feedback
    == "Understands dictionary structure."
)

print(f"\nPASSED: {passed}/11")
print("ALL EVIDENCE POLICY TESTS PASSED")
