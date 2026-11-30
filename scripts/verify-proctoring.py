import json
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

results = []


def check(name, operation):
    try:
        operation()
        results.append((name, True))
        print(f"PASS: {name}")
    except Exception as exc:
        results.append((name, False))
        print(f"FAIL: {name}: {exc}")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def get_json(url):
    with urllib.request.urlopen(url, timeout=15) as response:
        return json.load(response)


def command(args, cwd=ROOT):
    subprocess.run(args, cwd=cwd, check=True)


def backend_health():
    data = get_json("http://127.0.0.1:8000/health")
    require(data.get("backend") == "ok", data)
    require(data.get("ollama") == "ok", data)
    require(data.get("model_available") is True, data)


def audio_health():
    data = get_json("http://127.0.0.1:8001/health")
    require(data.get("model_loaded") is True, data)
    require(data.get("tts_loaded") is True, data)


def vision_health():
    data = get_json("http://127.0.0.1:8002/health")
    require(data.get("detector_loaded") is True, data)
    require(data.get("movement_loaded") is True, data)


def frontend_health():
    with urllib.request.urlopen(
        "http://localhost:8080", timeout=15
    ) as response:
        require(response.status == 200, response.status)


def ollama_health():
    data = get_json("http://127.0.0.1:11434/api/tags")
    models = [m["name"] for m in data["models"]]
    require("qwen2.5:1.5b" in models, models)


def database_health():
    command([
        "pg_isready",
        "-h", "127.0.0.1",
        "-p", "5432",
    ])


def api_routes():
    paths = get_json(
        "http://127.0.0.1:8000/openapi.json"
    )["paths"]

    base = "/api/interviews/{interview_id}"

    expected = {
        "/vision/detect": "post",
        "/verification/challenge": "post",
        "/verification/sample": "post",
        "/security/heartbeat": "post",
        "/security/summary": "get",
        "/security/timeline": "get",
    }

    for suffix, method in expected.items():
        require(
            method in paths.get(base + suffix, {}),
            f"Missing {method.upper()} {base + suffix}"
        )


def database_tables():
    code = """
from sqlalchemy import text
from database import SessionLocal

with SessionLocal() as db:
    for table in [
        "interview_security_state",
        "interview_security_events",
    ]:
        result = db.execute(
            text("SELECT to_regclass(:name)"),
            {"name": table},
        ).scalar_one()

        assert result is not None, table
        print("Table ready:", table)
"""

    command(
        [str(ROOT / "backend/.venv/bin/python"), "-c", code],
        ROOT / "backend",
    )


def backend_guards():
    source = (
        ROOT / "backend/interview_sessions.py"
    ).read_text()

    require(
        source.count(
            "Depends(require_secure_environment)"
        ) == 3,
        "Expected three backend security dependencies"
    )


def frontend_integrations():
    route = (
        ROOT / "src/routes/interview.$interviewId.tsx"
    ).read_text()

    report = (
        ROOT / "src/routes/reports.$interviewId.tsx"
    ).read_text()

    for marker in [
        "<CandidateCamera",
        "<SecurityPanel",
        "<ProctoringPrivacy",
        "useSecurityHeartbeat(",
        "useInterviewSecurity(",
    ]:
        require(marker in route, f"Missing {marker}")

    require(
        "<IntegrityReport" in report,
        "Integrity report missing"
    )


print("\n===== INTERVIEWAI FINAL REGRESSION =====\n")

check("Backend and AI health", backend_health)
check("Audio and TTS health", audio_health)
check("Vision service health", vision_health)
check("Frontend health", frontend_health)
check("Ollama model availability", ollama_health)
check("PostgreSQL availability", database_health)
check("Proctoring API registration", api_routes)
check("Security database tables", database_tables)
check("Backend security guard integration", backend_guards)
check("Frontend component integration", frontend_integrations)

check(
    "Python compilation",
    lambda: command([
        str(ROOT / "backend/.venv/bin/python"),
        "-m", "compileall", "-q",
        "backend", "vision_service",
        "-x", r"/(\.venv|venv)/",
    ])
)

check(
    "TypeScript compilation",
    lambda: command(["bunx", "tsc", "--noEmit"])
)

check(
    "Production frontend build",
    lambda: command(["bun", "run", "build"])
)

check(
    "Git diff validation",
    lambda: command(["git", "diff", "--check"])
)

print("\n===== FINAL RESULTS =====")

for name, passed in results:
    print(f"{'PASS' if passed else 'FAIL'}: {name}")

passed = sum(ok for _, ok in results)

print(f"\nTOTAL: {passed}/{len(results)} passed")

if passed == len(results):
    print("TECHNICAL SMOKE CHECKS PASSED")
else:
    print("REGRESSION ISSUES REQUIRE ATTENTION")

raise SystemExit(0 if passed == len(results) else 1)
