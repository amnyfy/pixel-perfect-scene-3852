from fastapi import FastAPI
from fastapi.testclient import TestClient

from rate_limit import (
    RateLimitMiddleware,
    RateLimiter,
    get_operation,
    RULES,
)

app = FastAPI()
app.add_middleware(RateLimitMiddleware)


@app.post("/api/auth/login")
def login():
    return {"status": "test"}


@app.get("/health")
def health():
    return {"status": "ok"}


client = TestClient(app)

passed = 0


def check(label, condition):
    global passed

    if not condition:
        raise AssertionError(f"FAIL: {label}")

    passed += 1
    print(f"PASS: {label}")


for index in range(RULES["login"]):
    response = client.post("/api/auth/login")

    check(
        f"Login request {index + 1} allowed",
        response.status_code == 200,
    )

response = client.post("/api/auth/login")

check(
    "Excess login request blocked",
    response.status_code == 429,
)

check(
    "Retry-After header returned",
    int(response.headers.get("Retry-After", "0")) > 0,
)

check(
    "Health endpoint remains accessible",
    all(
        client.get("/health").status_code == 200
        for _ in range(150)
    ),
)

check(
    "Speech-to-text route classified correctly",
    get_operation(
        "POST",
        "/api/interviews/test-id/transcribe",
    ) == "transcribe",
)

check(
    "Text-to-speech route classified correctly",
    get_operation(
        "GET",
        "/api/interviews/test-id/questions/q1/audio",
    ) == "speech",
)

check(
    "Answer submission classified correctly",
    get_operation(
        "POST",
        "/api/interviews/test-id/answer",
    ) == "question",
)

check(
    "Assessment generation classified correctly",
    get_operation(
        "POST",
        "/api/interviews/test-id/complete",
    ) == "report",
)

limiter = RateLimiter()

for _ in range(RULES["login"]):
    limiter.allow("client-a", "login")

check(
    "Client A blocked after limit",
    not limiter.allow("client-a", "login")[0],
)

check(
    "Client B unaffected by Client A",
    limiter.allow("client-b", "login")[0],
)

check(
    "Different operations remain independent",
    limiter.allow("client-a", "transcribe")[0],
)

client.close()

print("\n" + "=" * 45)
print(f"PASSED: {passed}")
print("ALL RATE LIMIT TESTS PASSED")
print("=" * 45)
