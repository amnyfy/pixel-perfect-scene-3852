import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"

HTTP_METHODS = {
    "get", "post", "put", "patch",
    "delete", "options", "head"
}

print("===== BACKEND SECURITY INVENTORY =====")

for path in sorted(BACKEND.glob("*.py")):
    if path.name.startswith((
        "test_", "verify_", "benchmark_", "audit_"
    )):
        continue

    try:
        tree = ast.parse(path.read_text())
    except SyntaxError:
        print("PARSE ERROR:", path.name)
        continue

    routes = []

    for node in tree.body:
        if not isinstance(
            node,
            (ast.FunctionDef, ast.AsyncFunctionDef)
        ):
            continue

        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue

            if not isinstance(
                decorator.func, ast.Attribute
            ):
                continue

            method = decorator.func.attr

            if method not in HTTP_METHODS:
                continue

            route = "<dynamic>"

            if (
                decorator.args
                and isinstance(
                    decorator.args[0], ast.Constant
                )
            ):
                route = decorator.args[0].value

            dependencies = []

            for item in ast.walk(node.args):
                if not isinstance(item, ast.Call):
                    continue

                name = ast.unparse(item.func)

                if name.split(".")[-1] == "Depends":
                    if item.args:
                        dependencies.append(
                            ast.unparse(item.args[0])
                        )

            for keyword in decorator.keywords:
                if keyword.arg == "dependencies":
                    dependencies.append(
                        ast.unparse(keyword.value)
                    )

            calls = {
                ast.unparse(item.func)
                for item in ast.walk(node)
                if isinstance(item, ast.Call)
            }

            routes.append({
                "method": method.upper(),
                "path": route,
                "function": node.name,
                "dependencies": dependencies,
                "ownership_check": any(
                    "owned_interview" in call
                    for call in calls
                ),
                "line": node.lineno,
            })

    if routes:
        print(f"\n===== {path.name} =====")

        for route in routes:
            print(route)

print("\n===== SECURITY FILE INVENTORY =====")

keywords = (
    "auth", "security", "identity", "verification",
    "rate_limit", "request_limit", "cors",
    "database", "privacy", "token", "password"
)

for path in sorted(BACKEND.glob("*.py")):
    if any(word in path.name for word in keywords):
        print(
            path.name,
            "| lines:",
            len(path.read_text().splitlines())
        )

print("\n===== SECURITY TEST INVENTORY =====")

for path in sorted(BACKEND.glob("test_*.py")):
    if any(word in path.name for word in keywords):
        print(path.name)

print("\n===== ENVIRONMENT VARIABLE NAMES =====")

names = set()

for path in BACKEND.glob("*.py"):
    tree = ast.parse(path.read_text())

    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue

        function = ast.unparse(node.func)

        if function not in (
            "os.getenv", "os.environ.get", "getenv"
        ):
            continue

        if (
            node.args
            and isinstance(node.args[0], ast.Constant)
            and isinstance(node.args[0].value, str)
        ):
            names.add(node.args[0].value)

for name in sorted(names):
    print(name)

print("\nSECURITY INVENTORY COMPLETED")
