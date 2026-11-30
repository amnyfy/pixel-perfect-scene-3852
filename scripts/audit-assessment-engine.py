import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"

POLICIES = [
    "assessment_policy.py",
    "scoring_policy.py",
    "evidence_policy.py",
    "recommendation_policy.py",
    "adaptive_policy.py",
]

print("===== ASSESSMENT POLICY SOURCE =====")

for name in POLICIES:
    path = BACKEND / name

    print(f"\n===== {name} =====")

    if not path.exists():
        print("MISSING FILE")
        continue

    print(path.read_text())


print("\n===== MAIN ASSESSMENT ENGINE =====")

path = BACKEND / "main.py"
source = path.read_text()
tree = ast.parse(source)

for node in tree.body:

    if isinstance(node, (ast.Import, ast.ImportFrom)):
        print(ast.get_source_segment(source, node))
        continue

    if isinstance(node, ast.ClassDef):
        print(ast.get_source_segment(source, node))
        print()
        continue

    if isinstance(
        node,
        (ast.FunctionDef, ast.AsyncFunctionDef)
    ):
        name = node.name.lower()

        if any(term in name for term in [
            "report",
            "assess",
            "grade",
            "score",
            "generate",
            "evidence",
            "feedback",
            "recommend",
            "plan",
        ]):
            print(ast.get_source_segment(source, node))
            print()


print("\n===== SAVED ASSESSMENT INTEGRATION =====")

path = BACKEND / "interview_sessions.py"
source = path.read_text()

for node in ast.parse(source).body:

    if isinstance(
        node,
        (ast.FunctionDef, ast.AsyncFunctionDef)
    ):
        if any(term in node.name for term in [
            "complete",
            "report",
            "serialize",
        ]):
            print(ast.get_source_segment(source, node))
            print()


print("\n===== ASSESSMENT TEST INVENTORY =====")

for path in sorted(BACKEND.glob("test*.py")):

    if not any(term in path.name for term in [
        "assessment",
        "scoring",
        "evidence",
        "recommendation",
        "report",
        "adaptive",
    ]):
        continue

    print(f"\n{path.name}")

    try:
        tree = ast.parse(path.read_text())

        for node in ast.walk(tree):
            if isinstance(
                node,
                (ast.FunctionDef, ast.AsyncFunctionDef)
            ) and node.name.startswith("test_"):
                print(" -", node.name)

    except SyntaxError as exc:
        print("SYNTAX ERROR:", exc)


print("\n===== ASSESSMENT AUDIT COMPLETE =====")
