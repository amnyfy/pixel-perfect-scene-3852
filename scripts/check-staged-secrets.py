import re
import subprocess
import sys

patterns = {
    "Private key": re.compile(
        r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----"
    ),
    "GitHub token": re.compile(
        r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}"
        r"|github_pat_[A-Za-z0-9_]{30,})\b"
    ),
    "API key": re.compile(
        r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b"
    ),
    "AWS access key": re.compile(
        r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"
    ),
    "JWT token": re.compile(
        r"\beyJ[A-Za-z0-9_-]{8,}"
        r"\.[A-Za-z0-9_-]{8,}"
        r"\.[A-Za-z0-9_-]{8,}\b"
    ),
    "Database URL with credentials": re.compile(
        r"postgres(?:ql)?(?:\+\w+)?://"
        r"[^/\s:@]+:[^@\s/]+@"
    ),
    "Possible hardcoded credential": re.compile(
        r"""(?i)\b(?:password|secret_key|jwt_secret|api_key)"""
        r"""\s*[:=]\s*["'][^"'\n]{8,}["']"""
    ),
}

raw = subprocess.check_output([
    "git", "diff", "--cached",
    "--name-only", "--diff-filter=ACMR", "-z",
])

files = [
    name for name in raw.decode().split("\0")
    if name
]

flagged = 0
screened = 0
skipped = 0

for name in files:
    content = subprocess.check_output([
        "git", "show", ":" + name
    ])

    if b"\0" in content:
        skipped += 1
        continue

    screened += 1

    for number, line in enumerate(
        content.decode(
            "utf-8", errors="replace"
        ).splitlines(), 1
    ):
        for label, pattern in patterns.items():
            if pattern.search(line):
                print(
                    f"REVIEW: {name}:{number}: {label}"
                )
                flagged += 1

print("\n===== SCREENING SUMMARY =====")
print("Staged files:", len(files))
print("Text files screened:", screened)
print("Binary files skipped:", skipped)
print("Potential credential matches:", flagged)

if flagged:
    print("STOP: Review matches before committing.")
    sys.exit(1)

print("PASS: Staged credential pattern screening.")
