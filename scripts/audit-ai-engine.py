import ast
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"


def section(name):
    print("\n" + "=" * 60)
    print(name)
    print("=" * 60)


section("1. AI SERVICE HEALTH")

for url in [
    "http://127.0.0.1:8000/health",
    "http://127.0.0.1:11434/api/tags",
]:
    try:
        with urllib.request.urlopen(
            url, timeout=10
        ) as response:
            print(json.dumps(
                json.load(response),
                indent=2
            ))
    except Exception as exc:
        print("ERROR:", exc)


section("2. AI POLICY SOURCE FILES")

names = [
    "question_policy.py",
    "interview_policy.py",
    "adaptive_policy.py",
    "question_quality.py",
    "assessment_policy.py",
    "scoring_policy.py",
    "evidence_policy.py",
    "recommendation_policy.py",
]

for name in names:
    path = BACKEND / name

    print("\n---", name, "---")

    if path.exists():
        print(path.read_text())
    else:
        print("MISSING")


section("3. MAIN AI ENGINE FUNCTIONS")

path = BACKEND / "main.py"
source = path.read_text()
tree = ast.parse(source)

keywords = [
    "generate",
    "question",
    "plan",
    "topic",
    "difficulty",
    "analyze",
    "analysis",
    "duplicate",
    "normalize",
    "skill",
    "history",
]

for node in tree.body:
    if not isinstance(
        node,
        (ast.FunctionDef, ast.AsyncFunctionDef)
    ):
        continue

    if any(
        word in node.name.lower()
        for word in keywords
    ):
        print("\n---", node.name, "---")
        print(ast.get_source_segment(source, node))


section("4. INTERVIEW SESSION INTEGRATION")

path = BACKEND / "interview_sessions.py"

if path.exists():
    print(path.read_text())
else:
    print("MISSING")


section("5. SESSION SCHEMAS")

path = BACKEND / "session_schemas.py"

if path.exists():
    print(path.read_text())
else:
    print("MISSING")


section("6. AI TEST INVENTORY")

for path in sorted(BACKEND.glob("test*.py")):
    try:
        tree = ast.parse(path.read_text())

        functions = [
            node.name
            for node in ast.walk(tree)
            if isinstance(
                node,
                (ast.FunctionDef, ast.AsyncFunctionDef)
            )
            and node.name.startswith("test")
        ]

        print(path.name)

        for name in functions:
            print("  ", name)

    except Exception as exc:
        print(path.name, "ERROR:", exc)


section("AI ENGINE AUDIT COMPLETE")
