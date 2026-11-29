import httpx

BASE_URL = "http://127.0.0.1:8000"

passed = 0


def check(label, condition):
    global passed

    if not condition:
        raise AssertionError(f"FAIL: {label}")

    passed += 1
    print(f"PASS: {label}")


with httpx.Client(timeout=15) as client:

    for origin in [
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ]:
        response = client.options(
            BASE_URL + "/api/interviews",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers":
                    "authorization,content-type",
            },
        )

        check(
            f"Allowed origin: {origin}",
            response.status_code == 200
            and response.headers.get(
                "access-control-allow-origin"
            ) == origin,
        )

    response = client.options(
        BASE_URL + "/api/interviews",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "POST",
        },
    )

    check(
        "Untrusted origin preflight rejected",
        response.status_code == 400,
    )

    check(
        "Untrusted origin not granted CORS access",
        "access-control-allow-origin"
        not in response.headers,
    )

    response = client.get(
        BASE_URL + "/api/interviews",
        headers={
            "Origin": "http://localhost:8080",
        },
    )

    check(
        "Authentication still required",
        response.status_code == 401,
    )

    check(
        "CORS headers preserved on authentication errors",
        response.headers.get(
            "access-control-allow-origin"
        ) == "http://localhost:8080",
    )

    response = client.get(BASE_URL + "/health")

    check(
        "Backend remains healthy",
        response.status_code == 200,
    )

print("\n" + "=" * 45)
print(f"PASSED: {passed}")
print("ALL CORS TESTS PASSED")
print("=" * 45)
