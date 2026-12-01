import ast
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

selected = []
excluded = []

for path in sorted(ROOT.glob("test_*.py")):
    tree = ast.parse(path.read_text())

    interactive = any(
        isinstance(node, ast.Call)
        and (
            (
                isinstance(node.func, ast.Name)
                and node.func.id == "input"
            )
            or (
                isinstance(node.func, ast.Attribute)
                and node.func.attr in ("getpass", "input")
            )
        )
        for node in ast.walk(tree)
    )

    unittest_module = any(
        isinstance(node, ast.ClassDef)
        and any(
            ast.unparse(base).split(".")[-1]
            in ("TestCase", "IsolatedAsyncioTestCase")
            for base in node.bases
        )
        for node in tree.body
    )

    if interactive:
        excluded.append(
            (path.name, "Interactive input")
        )
    elif not unittest_module:
        excluded.append(
            (path.name, "Non-unittest script")
        )
    else:
        selected.append(path.stem)

print("===== SELECTED TEST MODULES =====", flush=True)

for module in selected:
    print(module, flush=True)

print("\n===== EXCLUDED MODULES =====", flush=True)

for name, reason in excluded:
    print(f"{name}: {reason}", flush=True)

if not selected:
    raise SystemExit("No test modules selected")

print("\n===== BACKEND REGRESSION =====", flush=True)

result = subprocess.run(
    [
        sys.executable,
        "-m",
        "unittest",
        *selected,
        "-v",
    ],
    cwd=ROOT,
    stdin=subprocess.DEVNULL,
    timeout=600,
)

print(
    "\nRegression exit code:",
    result.returncode,
    flush=True,
)

raise SystemExit(result.returncode)
