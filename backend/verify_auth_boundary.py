import httpx

BASE = "http://127.0.0.1:8000"

HEADERS = {
    "missing_token": {},
    "empty_bearer": {
        "Authorization": "Bearer"
    },
    "invalid_token": {
        "Authorization": "Bearer invalid-token"
    },
    "malformed_jwt": {
        "Authorization": "Bearer abc.def.ghi"
    },
    "wrong_scheme": {
        "Authorization": "Basic invalid"
    },
}

ENDPOINTS = [
    "/api/auth/me",
    "/api/interviews",
]

passed = 0
failed = 0

with httpx.Client(timeout=15) as client:

    print("===== AUTHENTICATION BOUNDARY =====")

    for endpoint in ENDPOINTS:
        for name, headers in HEADERS.items():

            response = client.get(
                BASE + endpoint,
                headers=headers,
            )

            success = response.status_code == 401

            if success:
                passed += 1
            else:
                failed += 1

            print(
                "PASS" if success else "FAIL",
                endpoint,
                name,
                response.status_code,
            )

    print("\n===== PUBLIC HEALTH CHECK =====")

    response = client.get(BASE + "/health")

    if response.status_code == 200:
        passed += 1
        print("PASS: Health endpoint available")
    else:
        failed += 1
        print("FAIL: Health endpoint unavailable")

print("\n===== SUMMARY =====")
print("Passed:", passed)
print("Failed:", failed)
print("Total:", passed + failed)

raise SystemExit(1 if failed else 0)
