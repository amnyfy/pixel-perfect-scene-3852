import ast
import json
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def section(title):
    print(f"\n{'=' * 60}")
    print(title)
    print('=' * 60)

def command(args):
    try:
        result = subprocess.run(
            args,
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )
        print(result.stdout.strip())
        if result.stderr:
            print(result.stderr.strip())
        print("Exit code:", result.returncode)
    except Exception as exc:
        print("ERROR:", exc)

def request(url):
    try:
        with urllib.request.urlopen(
            url, timeout=10
        ) as response:
            print("HTTP:", response.status)
            if "json" in response.headers.get(
                "Content-Type", ""
            ):
                data = json.load(response)
                print(json.dumps(data, indent=2))
    except Exception as exc:
        print("ERROR:", exc)

section("1. PROJECT CHECKPOINT")

command(["git", "branch", "--show-current"])
command(["git", "log", "-1", "--oneline"])
command(["git", "status", "--short"])
command(["git", "diff", "--check"])

section("2. SERVICE HEALTH")

services = {
    "Frontend": "http://localhost:8080",
    "Backend": "http://127.0.0.1:8000/health",
    "Audio": "http://127.0.0.1:8001/health",
    "Vision": "http://127.0.0.1:8002/health",
    "Ollama": "http://127.0.0.1:11434/api/tags",
}

for name, url in services.items():
    print(f"\n--- {name} ---")
    request(url)

command([
    "pg_isready",
    "-h", "127.0.0.1",
    "-p", "5432",
])

section("3. BACKEND API INVENTORY")

try:
    with urllib.request.urlopen(
        "http://127.0.0.1:8000/openapi.json",
        timeout=10,
    ) as response:
        schema = json.load(response)

    for path, methods in sorted(
        schema["paths"].items()
    ):
        for method in methods:
            if method in {
                "get", "post", "put",
                "patch", "delete"
            }:
                print(f"{method.upper():7} {path}")

except Exception as exc:
    print("ERROR:", exc)

section("4. BACKEND SOURCE INVENTORY")

for folder in ["backend", "audio_service", "vision_service"]:
    print(f"\n--- {folder} ---")

    for path in sorted(
        (ROOT / folder).rglob("*.py")
    ):
        relative = path.relative_to(ROOT)

        if any(
            part in {
                ".venv", "venv", "__pycache__",
                "site-packages", "models"
            }
            for part in relative.parts
        ):
            continue

        try:
            source = path.read_text()
            tree = ast.parse(source)

            functions = [
                node.name
                for node in tree.body
                if isinstance(
                    node,
                    (ast.FunctionDef, ast.AsyncFunctionDef)
                )
            ]

            print(
                f"{relative}: "
                f"{len(source.splitlines())} lines"
            )

            if functions:
                print("  Functions:", ", ".join(functions))

        except Exception as exc:
            print(relative, "ERROR:", exc)

section("5. FRONTEND ROUTES")

for path in sorted(
    (ROOT / "src/routes").rglob("*.tsx")
):
    print(path.relative_to(ROOT))

section("6. FRONTEND SERVICES")

for path in sorted(
    (ROOT / "src/services").rglob("*.ts")
):
    print(path.relative_to(ROOT))

section("7. FRONTEND HOOKS")

for path in sorted(
    (ROOT / "src/hooks").glob("*")
):
    if path.is_file():
        print(path.relative_to(ROOT))

section("8. INTERVIEW COMPONENTS")

for path in sorted(
    (ROOT / "src/components/interview").glob("*.tsx")
):
    print(path.relative_to(ROOT))

section("9. TEST INVENTORY")

for folder in ["backend", "audio_service", "vision_service", "scripts"]:
    for path in sorted(
        (ROOT / folder).rglob("test*.py")
    ):
        relative = path.relative_to(ROOT)

        if not any(
            part in {".venv", "venv", "__pycache__"}
            for part in relative.parts
        ):
            print(relative)

section("10. SOURCE QUALITY INDICATORS")

markers = [
    "TODO",
    "FIXME",
    "Math.random(",
    "mockInterviews",
    "mockReport",
    "localStorage",
    "sessionStorage",
    "console.error(",
]

for extension in ["*.ts", "*.tsx"]:
    for path in (ROOT / "src").rglob(extension):
        try:
            lines = path.read_text().splitlines()

            for number, line in enumerate(lines, 1):
                found = [
                    marker for marker in markers
                    if marker in line
                ]

                if found:
                    print(
                        f"{path.relative_to(ROOT)}:"
                        f"{number}: {', '.join(found)}"
                    )

        except Exception:
            continue

section("11. TYPESCRIPT VERIFICATION")

try:
    result = subprocess.run(
        ["bunx", "tsc", "--noEmit"],
        cwd=ROOT,
        timeout=180,
    )
    print("TypeScript exit code:", result.returncode)
except Exception as exc:
    print("ERROR:", exc)

section("12. EXISTING REGRESSION SCRIPT")

regression = ROOT / "scripts/verify-proctoring.py"

if regression.exists():
    print("PASS: Proctoring regression script exists.")
else:
    print("WARNING: Regression script missing.")

section("APPLICATION AUDIT COMPLETE")
