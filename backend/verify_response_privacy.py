import httpx

BASE = "http://127.0.0.1:8000"

passed = 0
failed = 0


def check(label, condition):
    global passed, failed

    if condition:
        passed += 1
        print("PASS:", label)
    else:
        failed += 1
        print("FAIL:", label)


with httpx.Client(timeout=15) as client:

    for path in (
        "/api/auth/me",
        "/api/interviews",
    ):
        response = client.get(BASE + path)

        check(
            f"{path}: authentication required",
            response.status_code == 401,
        )

        check(
            f"{path}: caching prohibited",
            response.headers.get("cache-control")
            == "no-store",
        )

        check(
            f"{path}: content sniffing prohibited",
            response.headers.get(
                "x-content-type-options"
            ) == "nosniff",
        )

        check(
            f"{path}: referrer protection",
            response.headers.get("referrer-policy")
            == "no-referrer",
        )

    response = client.get(
        BASE + "/api/auth/me",
        headers={"Origin": "http://localhost:8080"},
    )

    check(
        "Allowed frontend origin preserved",
        response.headers.get(
            "access-control-allow-origin"
        ) == "http://localhost:8080",
    )

    response = client.get(BASE + "/health")

    check(
        "Public health endpoint available",
        response.status_code == 200,
    )

print("\n===== PRIVACY VERIFICATION =====")
print("Passed:", passed)
print("Failed:", failed)

raise SystemExit(1 if failed else 0)
