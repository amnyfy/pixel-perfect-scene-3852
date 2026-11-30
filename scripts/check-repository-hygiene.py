import subprocess
from pathlib import Path

raw = subprocess.check_output([
    "git", "ls-files",
    "--cached",
    "--others",
    "--exclude-standard",
    "-z",
])

files = sorted(set(
    p for p in raw.decode().split("\0") if p
))

sensitive_suffixes = {
    ".bak", ".backup", ".dump",
    ".pem", ".key", ".p12",
    ".sqlite", ".sqlite3",
    ".onnx", ".task", ".safetensors",
    ".wav", ".webm", ".mp3",
    ".m4a", ".aiff", ".ogg",
}

flagged = []

for name in files:
    path = Path(name)

    if not path.is_file():
        continue

    env_file = (
        path.name == ".env"
        or path.name.startswith(".env.")
    ) and path.name != ".env.example"

    local_directory = any(
        part in {
            ".venv", "venv",
            "__pycache__", "node_modules",
        }
        for part in path.parts
    )

    if (
        env_file
        or local_directory
        or path.suffix.lower() in sensitive_suffixes
        or path.stat().st_size > 10 * 1024 * 1024
    ):
        flagged.append(name)

print("Files screened:", len(files))
print("Flagged files:", len(flagged))

for name in flagged:
    print("REVIEW:", name)

if flagged:
    raise SystemExit(1)

print("PASS: Repository filename and size screening.")
