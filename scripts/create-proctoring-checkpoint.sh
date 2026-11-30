#!/usr/bin/env bash

set -euo pipefail

cd "$HOME/Desktop/interview-ai"

echo "===== REGRESSION CHECKS ====="

python3.13 scripts/verify-proctoring.py

echo "===== CURRENT BRANCH ====="

git branch --show-current

echo "===== STAGING SOURCE ====="

git add -- \
    .gitignore \
    backend \
    src \
    vision_service \
    scripts

echo "===== CHECKING STAGED FILES ====="

python3.13 - <<'PY'
import subprocess
from pathlib import Path

files = subprocess.check_output(
    ["git", "diff", "--cached", "--name-only",
     "--diff-filter=ACMR", "-z"]
).decode().split("\0")

blocked = []

extensions = {
    ".onnx", ".task", ".tflite",
    ".safetensors", ".wav", ".webm",
    ".mp3", ".m4a", ".aiff", ".ogg",
    ".dump", ".backup", ".pem", ".key",
}

for name in files:
    if not name:
        continue

    p = Path(name)

    sensitive = (
        (p.name.startswith(".env")
         and p.name != ".env.example")
        or p.suffix.lower() in extensions
        or ".venv" in p.parts
        or "venv" in p.parts
        or "__pycache__" in p.parts
        or name.startswith("vision_service/models/")
    )

    if sensitive:
        blocked.append(name)

    if p.is_file() and p.stat().st_size > 20 * 1024 * 1024:
        blocked.append(name)

if blocked:
    print("STOP: Review these staged files:")
    for name in sorted(set(blocked)):
        print(name)
    raise SystemExit(1)

print("PASS: Staged artifact filename checks.")
PY

git diff --cached --check

echo "===== STAGED SUMMARY ====="

git diff --cached --stat

echo "===== STAGED FILES ====="

git diff --cached --name-only

echo "===== MANUAL REVIEW REQUIRED ====="

echo "Review staged source for credentials and private data."
echo "Confirm browser acceptance tests before continuing."

read -r -p "Create and push checkpoint? Type YES: " answer

if [ "$answer" != "YES" ]; then
    echo "Checkpoint cancelled."
    exit 0
fi

if ! git diff --cached --quiet; then
    git commit -m "Implement interview proctoring and integrity monitoring"
fi

echo "===== GITHUB BACKUP ====="

git push origin HEAD:refs/heads/interview-ai-proctoring-checkpoint

echo "===== CHECKPOINT VERIFICATION ====="

LOCAL=$(git rev-parse HEAD)

REMOTE=$(git ls-remote origin \
    refs/heads/interview-ai-proctoring-checkpoint \
    | awk '{print $1}')

echo "Local commit:  $LOCAL"
echo "Remote commit: $REMOTE"

if [ "$LOCAL" != "$REMOTE" ]; then
    echo "FAIL: Checkpoint mismatch."
    exit 1
fi

echo "PASS: GitHub checkpoint verified."

git status --short

echo "===== CHECKPOINT COMPLETE ====="
