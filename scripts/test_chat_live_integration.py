
from getpass import getpass
from uuid import uuid4

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

print("REAL CHAT API INTEGRATION TEST")
print("Use your assigned IT employee account.")

email = input("Email: ").strip()
password = getpass("Password: ")

# 1. Real login
login_response = client.post(
    "/api/v1/auth/login",
    json={
        "email": email,
        "password": password,
    },
)

assert login_response.status_code == 200, (
    f"Login failed: HTTP {login_response.status_code} "
    f"{login_response.text}"
)

token = login_response.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

print("\nPASS: Real authentication successful.")

# 2. Verify authenticated user
me_response = client.get(
    "/api/v1/auth/me",
    headers=headers,
)

assert me_response.status_code == 200

user = me_response.json()
assert user["id"] == 1, "Unexpected authenticated user."
print("PASS: Authenticated IT employee verified.")

# 3. Create a unique conversation thread
thread_id = f"live-api-{uuid4().hex}"

print("\nTEST 1: First chat request")

response1 = client.post(
    "/api/v1/chat/ask",
    headers=headers,
    json={
        "question": "Explain Python variables.",
        "limit": 5,
        "thread_id": thread_id,
    },
)

assert response1.status_code == 200, (
    f"Chat failed: HTTP {response1.status_code} "
    f"{response1.text}"
)

result1 = response1.json()
history1 = result1.get("conversation_history", [])

assert len(history1) == 2

print("PASS: First chat request completed.")
print("Route:", result1["route"])
print("History messages:", len(history1))

# 4. Continue the same conversation
print("\nTEST 2: Follow-up chat request")

response2 = client.post(
    "/api/v1/chat/ask",
    headers=headers,
    json={
        "question": "Give me a simple example of them.",
        "limit": 5,
        "thread_id": thread_id,
    },
)

assert response2.status_code == 200, (
    f"Follow-up failed: HTTP {response2.status_code} "
    f"{response2.text}"
)

result2 = response2.json()
history2 = result2.get("conversation_history", [])

assert len(history2) == 4

assert history2[0]["content"] == "Explain Python variables."
assert history2[2]["content"] == (
    "Give me a simple example of them."
)

print("PASS: Follow-up request completed.")
print("Standalone question:", result2["standalone_question"])
print("History messages:", len(history2))

print("\nREAL CHAT API + MEMORY INTEGRATION PASSED")

# Avoid retaining the token in this test script.
token = None
headers = None
password = None
