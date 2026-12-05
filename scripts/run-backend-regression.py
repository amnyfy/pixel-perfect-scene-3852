"""Run automated unittest modules without importing legacy live scripts."""

import ast
import os
import sys
import unittest
from pathlib import Path

root = Path(__file__).resolve().parents[1]
backend = root / "backend"

os.chdir(backend)
sys.path.insert(0, str(backend))

legacy_scripts = {
    "test_assessment_accuracy",
    "test_assessment_resistance",
    "test_audio_integration",
    "test_cross_account_security",
    "test_interview_session",
    "test_tts_integration",
}

modules = []
deferred = []

for path in sorted(backend.glob("test_*.py")):
    name = path.stem

    if name in legacy_scripts:
        deferred.append(name)
        continue

    tree = ast.parse(
        path.read_text(),
        filename=str(path),
    )

    has_test_class = any(
        isinstance(node, ast.ClassDef)
        and any(
            isinstance(method, (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ))
            and method.name.startswith("test_")
            for method in node.body
        )
        for node in tree.body
    )

    if has_test_class:
        modules.append(name)
    else:
        deferred.append(name)

print("Automated modules:", len(modules))
print("Deferred standalone modules:", len(deferred))

for name in deferred:
    print("DEFERRED:", name)

assert modules, "No automated tests discovered."

required = {
    "test_passkey_crypto",
    "test_passkey_policy",
    "test_passkey_api",
    "test_passkey_session_binding",
    "test_passive_api_integration",
    "test_passive_request_policy",
    "test_passive_session_policy",
    "test_passive_response_policy",
    "test_candidate_enrollment_integration",
}

missing = required.difference(modules)

assert not missing, (
    "Required Module 14 tests missing: "
    + ", ".join(sorted(missing))
)

suite = unittest.defaultTestLoader.loadTestsFromNames(
    modules
)

result = unittest.TextTestRunner(
    verbosity=1
).run(suite)

print("Tests executed:", result.testsRun)
print("Failures:", len(result.failures))
print("Errors:", len(result.errors))
print("Skipped:", len(result.skipped))

sys.exit(0 if result.wasSuccessful() else 1)
