import httpx

BASE = "http://127.0.0.1:8000"
ID = "00000000-0000-0000-0000-000000000000"

PREFIX = "/api/interviews/{interview_id}"

passed = 0
failed = 0

with httpx.Client(timeout=15) as client:

    response = client.get(f"{BASE}/openapi.json")
    response.raise_for_status()

    paths = response.json()["paths"]

    print("===== DISCOVERED INTERVIEW ROUTES =====")

    for path, operations in paths.items():
        if path.startswith(PREFIX):
            methods = [
                method.upper()
                for method in operations
                if method in {
                    "get", "post", "put",
                    "patch", "delete"
                }
            ]

            print(", ".join(methods), path)

    cases = [
        (
            "Security heartbeat",
            "POST",
            PREFIX + "/security/heartbeat",
            {
                "fullscreen": True,
                "visible": True,
                "focused": True,
                "camera_ready": True,
            },
        ),
        (
            "Security summary",
            "GET",
            PREFIX + "/security/summary",
            None,
        ),
        (
            "Security timeline",
            "GET",
            PREFIX + "/security/timeline",
            None,
        ),
        (
            "Security event delivery",
            "POST",
            PREFIX + "/security/events",
            {"events": []},
        ),
        (
            "Presence challenge",
            "POST",
            PREFIX + "/verification/challenge",
            None,
        ),
    ]

    print("\n===== ACTION ROUTE DISCOVERY =====")

    for action in ("start", "answer", "complete"):

        matches = [
            path for path, operations in paths.items()
            if path.startswith(PREFIX + "/")
            and path.endswith("/" + action)
            and "post" in operations
        ]

        if len(matches) != 1:
            print(
                f"REVIEW: {action}: "
                f"expected one route, found {matches}"
            )
            failed += 1
            continue

        route = matches[0]

        print(f"Discovered {action}: {route}")

        payload = (
            {
                "question_id": ID,
                "answer": "Authentication test",
            }
            if action == "answer"
            else None
        )

        cases.append((
            f"Interview {action}",
            "POST",
            route,
            payload,
        ))

    print("\n===== LIVE AUTHENTICATION CHECKS =====")

    for name, method, path, payload in cases:

        if (
            path not in paths
            or method.lower() not in paths[path]
        ):
            print(f"REVIEW: {name}: route unavailable")
            failed += 1
            continue

        url = BASE + path.replace(
            "{interview_id}", ID
        )

        kwargs = (
            {"json": payload}
            if payload is not None
            else {}
        )

        result = client.request(
            method,
            url,
            **kwargs,
        )

        if result.status_code == 401:
            print(f"PASS: {name}: HTTP 401")
            passed += 1
        else:
            print(
                f"REVIEW: {name}: "
                f"HTTP {result.status_code}"
            )
            failed += 1

print("\n===== FINAL RESULTS =====")
print(f"Passed: {passed}/8")
print(f"Requires review: {failed}")

raise SystemExit(
    0 if passed == 8 and failed == 0 else 1
)
